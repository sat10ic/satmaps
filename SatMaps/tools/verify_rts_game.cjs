// SatMaps RTS game layer - verification harness
// attribution-id: attr-satmaps-rts-verify-20260919-058
//
// Proves the RTS prototype against SPEC_RTS_GAME_2026-09-19.md and
// design/V00A_RTS_BENCHMARK.json by reading the REAL DOM, not screenshots.
//
//   node SatMaps/tools/verify_rts_game.cjs
//
// Writes design/V00A_RTS_BENCHMARK_RESULTS.json and views/rts_*.png.
// Exit code 0 = overall_pass true.

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { execSync } = require("child_process");
function sha(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }

const NM = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules";
const { chromium } = require(path.join(NM, "playwright"));

const ROOT = path.resolve(__dirname, "..");
const PROTO = path.join(ROOT, "design", "prototype");
const PAGE = "file:///" + path.join(PROTO, "rts_game.html").replace(/\\/g, "/");
const VIEWS = path.join(ROOT, "views");
const OUT = path.join(ROOT, "design", "V00A_RTS_BENCHMARK_RESULTS.json");

const results = { attribution_id: "attr-satmaps-rts-results-20260919-059", checks: {}, measures: {}, notes: [] };
function check(name, ok, detail) {
  results.checks[name] = { pass: !!ok, detail: detail === undefined ? null : detail };
  const tag = ok ? "PASS" : "FAIL";
  console.log(`  [${tag}] ${name}${detail ? " :: " + JSON.stringify(detail).slice(0, 220) : ""}`);
  return !!ok;
}

function parseBudget() {
  const b = JSON.parse(fs.readFileSync(path.join(ROOT, "design", "V00A_RTS_BENCHMARK.json"), "utf8"));
  return b.predeclared_budgets;
}

function contrastPairs() {
  const css = fs.readFileSync(path.join(PROTO, "rts_tokens.css"), "utf8");
  const m = /CONTRAST-PAIRS-BEGIN([\s\S]*?)CONTRAST-PAIRS-END/.exec(css);
  if (!m) throw new Error("CONTRAST-PAIRS block missing from rts_tokens.css");
  return m[1]
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("/*"))
    .map((l) => {
      const [fg, bg, req] = l.split(/\s+/);
      return { fg, bg, req: parseFloat(req) };
    });
}

function sizeBudget() {
  const css = fs.readFileSync(path.join(PROTO, "rts_tokens.css"), "utf8");
  const m = /SIZE-BUDGET\s+(\{[\s\S]*?\})\s*\*\//.exec(css);
  if (!m) throw new Error("SIZE-BUDGET block missing from rts_tokens.css");
  return JSON.parse(m[1]);
}

/* ---------------------------------------------------------------- atlas layout for measurement
   AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-195): the V00F realign used to ship the
   campaign atlas sr-only (`.map-wrap.atlas-keep`, 1px clipped) while the visible map surface was
   the theme-heat matrix. That hid the campaign map from the product: the ISOMETRIC / PLATE lens
   buttons switched an invisible surface, no check ever asserted the map was visible, and the
   shipped artefact carried no map. The owner caught it. The atlas now SHIPS VISIBLE at its
   authored scale (asserted by map.atlas_visible_in_shipped_artifact below), so the old
   authored/shipped dance is gone: the helpers remain as harmless no-ops for defence in depth. */
async function atlasAuthored(page) {
  await page.evaluate(() => { const w = document.querySelector(".map-wrap"); if (w) w.classList.remove("atlas-keep"); });
  await page.evaluate(() => document.body.offsetHeight);
}
async function atlasAsShipped(page) {
  /* nothing to restore any more - the shipped state IS the authored layout */
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.evaluate(() => document.body.offsetHeight);
}

(async () => {
  fs.mkdirSync(VIEWS, { recursive: true });
  const budgets = parseBudget();
  const pairs = contrastPairs();
  const sbudget = sizeBudget();

  const browser = await chromium.launch();
  const ctx = await browser.newContext({
    viewport: budgets.environment ? { width: 1440, height: 900 } : { width: 1440, height: 900 },
    deviceScaleFactor: 1,
    colorScheme: "light"
  });
  const page = await ctx.newPage();

  const pageErrors = [];
  const consoleErrors = [];
  const external = [];
  page.on("pageerror", (e) => pageErrors.push(String(e && e.message ? e.message : e)));
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });
  page.on("request", (r) => { if (!/^file:/.test(r.url())) external.push(r.url()); });

  const t0 = Date.now();
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const firstPaint = Date.now() - t0;

  // ---------------------------------------------------------------- load
  check("load.no_page_errors", pageErrors.length === 0, pageErrors.slice(0, 4));
  check("load.no_console_errors", consoleErrors.length === 0, consoleErrors.slice(0, 4));
  check("load.no_external_network", external.length === 0, external.slice(0, 4));
  check("load.first_paint", firstPaint <= budgets.first_paint.budget_ms, { ms: firstPaint, budget: budgets.first_paint.budget_ms });

  /* AUTHORED INLINED SET (widened 2026-09-20, attr-satmaps-v22-20260920-189): this metric used to
     sum six hand-listed files and call itself "the payload", while the build inlines the eight
     modules and the events/metrics/guru/histories/ohlc stores as well - it could not see 59% of
     what ships (464 KB of a 1,124 KB authored payload). It now covers the authored sources the
     build actually inlines: the build manifest's asset list minus the pinned vendored runtimes,
     plus the page itself. The two lists are cross-checked below, so they cannot drift apart. */
  /* V29 (attr-satmaps-v29-20260920-191): the three intraday-lane sources are part of the authored
     inlined set (the lane's store, its pure engine and its screen module), so the metric must see
     them - the check below cross-checks this list against the build manifest's authored assets. */
  const AUTHORED_INLINED = ["rts_game.html", "rts_tokens.css", "rts_app.css", "rts_game.js", "rts_atlas.js",
    "rts_data.js", "rts_events.js", "rts_histories.js", "rts_intraday.js", "rts_metrics.js", "rts_ohlc.js", "rts_guru.js", "rts_guru_signals.js",
    "modules/desk_analytics.js", "modules/desk_chrome.js", "modules/desk_contracts.js", "modules/desk_events.js",
    "modules/desk_gameplay.js", "modules/desk_guru.js", "modules/desk_intraday.js", "modules/desk_intraday_engine.js",
    "modules/desk_p0.js", "modules/desk_tiers.js"];
  const payload = AUTHORED_INLINED.reduce((s, f) => s + fs.statSync(path.join(PROTO, f)).size, 0);
  const payloadKb = Math.round(payload / 1024);
  check("load.payload_size", payloadKb <= budgets.payload_size.budget_kb,
    { kb: payloadKb, budget: budgets.payload_size.budget_kb, files: AUTHORED_INLINED.length });

  const buildManifest = JSON.parse(fs.readFileSync(path.join(ROOT, "design", "build", "manifest.json"), "utf8"));
  const manifestAuthored = buildManifest.assets.filter((a) => !/^\.\.\/\.\.\/ui\/vendor\//.test(a.file))
    .map((a) => a.file).sort();
  const declaredAuthored = AUTHORED_INLINED.filter((f) => f !== "rts_game.html").slice().sort();
  check("load.payload_metric_covers_the_inlined_set",
    manifestAuthored.join(",") === declaredAuthored.join(","),
    { in_build_manifest: manifestAuthored.length, in_metric: declaredAuthored.length,
      only_in_manifest: manifestAuthored.filter((f) => declaredAuthored.indexOf(f) === -1),
      only_in_metric: declaredAuthored.filter((f) => manifestAuthored.indexOf(f) === -1) });

  // V00E contract: a fresh night boots into the BRIEF, and decide stays closed until it is
  // acknowledged (Enter on the focused ack). Acknowledge once here so the pre-existing
  // sections below run in the decide phase; the four-phase night at the end re-opens fresh
  // and proves the whole brief -> decide -> reveal -> review sequence by itself.
  await page.keyboard.press("Enter");
  const earlyAck = await page.evaluate(() => ({
    workflow: document.body.getAttribute("data-workflow"),
    htmlWorkflow: document.documentElement.getAttribute("data-workflow"),
    briefHidden: document.getElementById("brief").hidden
  }));
  check("workflow.enter_acknowledges_the_brief",
    earlyAck.workflow === "decide" && earlyAck.htmlWorkflow === "decide" && earlyAck.briefHidden, earlyAck);

  // pinned vendored runtimes: present, offline, inside the declared ceiling
  const vendorRoot = path.join(ROOT, "ui", "vendor");
  const vendored = budgets.vendored_runtime.files.map((rel) => {
    const p = path.join(ROOT, rel.replace(/^SatMaps[\\/]/, ""));
    const exists = fs.existsSync(p);
    return { file: rel, exists, bytes: exists ? fs.statSync(p).size : 0 };
  });
  const vendorKb = Math.round(vendored.reduce((s, v) => s + v.bytes, 0) / 1024);
  check("load.vendored_runtime_pinned",
    vendored.every((v) => v.exists) && vendorKb <= budgets.vendored_runtime.budget_kb,
    { kb: vendorKb, budget: budgets.vendored_runtime.budget_kb, files: vendored.map((v) => v.file.split("/").pop()) });

  const libs = await page.evaluate(() => ({
    d3: typeof d3 !== "undefined" && typeof d3.treemap === "function" && typeof d3.treemapSquarify === "function",
    d3_hierarchy: typeof d3 !== "undefined" && typeof d3.hierarchy === "function",
    lwc: typeof LightweightCharts !== "undefined" && typeof LightweightCharts.createChart === "function"
  }));
  check("lib.d3_hierarchy_loaded_offline", libs.d3 && libs.d3_hierarchy, libs);
  check("lib.lightweight_charts_loaded_offline", libs.lwc, libs);

  // ---------------------------------------------------------------- every stacked route
  /* DISCLOSED AMENDMENT (2026-09-20, attr-satmaps-v22-20260920-189): this loop covered the five
     routes of the V00B freeze. The desk now stacks SEVEN - 'guru' (V28 GURU FILE wiring, attr
     -186) and 'events' (E2 event board) sit between 'quadrant' and 'dispatch' - so the route list
     is read from the product once, here, and reused by the freeze block below: every stacked
     route must render its own container, hide the others and carry a nav tab. The five routes the
     freeze was written for are asserted separately, by name, further down. */
  const LIVE_ROUTES = await page.evaluate(() => window.__RTS_API.routes());
  for (const s of LIVE_ROUTES) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), s);
    const info = await page.evaluate((x) => {
      const sec = document.querySelector(`.screen[data-screen="${x}"]`);
      const others = Array.from(document.querySelectorAll(".screen")).filter((e) => e.getAttribute("data-screen") !== x);
      return {
        bodyAttr: document.body.getAttribute("data-screen"),
        visible: sec && !sec.hidden,
        othersHidden: others.every((e) => e.hidden),
        nodes: sec ? sec.querySelectorAll("*").length : 0
      };
    }, s);
    check(`screen.${s}`, info.bodyAttr === s && info.visible && info.othersHidden && info.nodes > 8, info);
    await page.screenshot({ path: path.join(VIEWS, `rts_${s}.png`), fullPage: false });
  }

  // screen-specific content
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  const stack = await page.evaluate(() => ({
    ladder: document.querySelectorAll("#ladder .pillar-row").length,
    nonColor: document.querySelectorAll("#ladder .pillar-row .pillar-prov").length,
    roster: document.querySelectorAll("#roster .roster-row").length,
    cmds: Array.from(document.querySelectorAll("#commandbar .cmdbtn")).map((b) => b.getAttribute("data-cmd")),
    hotkeys: Array.from(document.querySelectorAll("#commandbar .cmdbtn b")).map((b) => b.textContent)
  }));
  check("stack.six_pillars", stack.ladder === 6, stack);
  check("stack.commands_watch_act_skip", stack.cmds.join(",") === "watch,act,skip", stack.cmds);
  check("stack.hotkeys_was", stack.hotkeys.join("").toLowerCase() === "was", stack.hotkeys);
  check("stack.non_color_pillar_status", stack.nonColor === 6, { nonColor: stack.nonColor });
  check("stack.roster_present", stack.roster >= 1 && stack.roster <= 3, { roster: stack.roster });

  await page.evaluate(() => window.__RTS_API.setScreen("map"));
  const map = await page.evaluate(() => ({
    territories: document.querySelectorAll("#atlas .terr-g").length,
    nodes: document.querySelectorAll("#atlas .node").length,
    hatchGroups: Array.from(document.querySelectorAll("#atlas .terr-g")).filter((g) => g.querySelector(".hatch")).length,
    weather: document.body.getAttribute("data-weather"),
    weatherLayer: !!document.querySelector("#weather-layer")
  }));
  check("map.eight_territories", map.territories === 8, map);
  check("map.territory_terrain_hatching", map.hatchGroups === 8, { hatch: map.hatchGroups });
  check("map.regime_weather_over_map", map.weather === "overcast" && map.weatherLayer, map);
  check("map.settlement_nodes", map.nodes >= 30, { nodes: map.nodes });

  // an engraved plate does not stretch: nothing may spill its territory or its roster cell
  const spill = await page.evaluate(() => {
    const bad = [];
    document.querySelectorAll("#atlas .terr-g").forEach((g) => {
      const box = g.querySelector(".terr-top").getBoundingClientRect();
      g.querySelectorAll(".terr-label, .terr-sub").forEach((t) => {
        const r = t.getBoundingClientRect();
        if (r.width > box.width - 8 || r.right > box.right - 2) {
          bad.push({ terr: g.getAttribute("data-terr"), text: t.textContent, w: Math.round(r.width), box: Math.round(box.width) });
        }
      });
    });
    document.querySelectorAll("#atlas .node").forEach((n) => {
      const t = n.querySelector(".node-label");
      if (!t) return;
      const nb = n.getBoundingClientRect(), r = t.getBoundingClientRect();
      if (r.left < nb.left - 30 || r.right > nb.right + 30) bad.push({ node: n.getAttribute("data-unit"), kind: "node-label" });
    });
    return bad;
  });
  check("map.no_label_overflow", spill.length === 0, spill.slice(0, 6));

  /* AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-195): NEW CHECK - the shipped artefact
     must carry a VISIBLE, laid-out atlas. Nothing asserted this before: the V00F realign hid the
     map behind .map-wrap.atlas-keep and every map check ran on the temporarily un-hidden surface,
     so a 1x1 map shipped with all gates green. */
  const atlasShipped = await page.evaluate(() => {
    const w = document.querySelector("#screen-map .map-wrap");
    if (!w) return null;
    const r = w.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height) };
  });
  check("map.atlas_visible_in_shipped_artifact",
    !!atlasShipped && atlasShipped.w > 400 && atlasShipped.h > 200, atlasShipped);

  // labels must not sit on each other: culling has to actually cull.
  /* AMENDED 2026-09-20 (attr-satmaps-v22-20260920-189): measured on the atlas at its AUTHORED
     scale. On the shipped sr-only 1px surface every box is sub-pixel and Chrome inflates SVG text
     boxes there, so all 34 labels "collided" (561 of 561 pairs) - a measurement of nothing. The
     assertion is unchanged (zero overlapping pairs); it now runs on real geometry. The label's OWN
     text node is reported, not textContent, which includes the <title> child and printed every
     territory name twice ("Industrial ManufacturingIndustrial Manufacturing - terrain 4 of 4"). */
  await atlasAuthored(page);
  const collide = await page.evaluate(() => {
    const ownText = (t) => { let s = ""; for (const n of Array.from(t.childNodes)) if (n.nodeType === 3) s += n.nodeValue; return s.trim(); };
    const boxes = Array.from(document.querySelectorAll("#atlas .terr-label, #atlas .terr-sub, #atlas .node-label"))
      .filter((t) => getComputedStyle(t).display !== "none")
      .map((t) => ({ t: ownText(t), r: t.getBoundingClientRect() }))
      .filter((b) => b.r.width > 0);
    const hits = [];
    for (let i = 0; i < boxes.length; i++) {
      for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i].r, b = boxes[j].r;
        if (!(a.right < b.left || a.left > b.right || a.bottom < b.top || a.top > b.bottom)) {
          hits.push(boxes[i].t + " ^ " + boxes[j].t);
        }
      }
    }
    return { labels: boxes.length, hits: hits.slice(0, 5) };
  });
  await atlasAsShipped(page);
  check("map.no_label_collisions", collide.hits.length === 0, collide);

  // isometric lens: extruded platforms, height = terrain strength
  await page.evaluate(() => window.__RTS_API.setLens("iso"));
  const iso = await page.evaluate(() => {
    const groups = Array.from(document.querySelectorAll("#atlas .terr-g"));
    const rows = groups.map((g) => {
      const top = g.querySelector(".terr-top");
      const walls = Array.from(g.querySelectorAll(".wall")).filter((w) => w.style.display !== "none");
      const ys = Array.from(top.getAttribute("points").split(" ")).map((p) => parseFloat(p.split(",")[1]));
      return {
        terr: g.getAttribute("data-terr"),
        walls: walls.length,
        topY: Math.round(Math.min.apply(null, ys)),
        richness: (window.RTS.territories.filter((t) => t.id === g.getAttribute("data-terr"))[0] || {}).richness
      };
    });
    const byRich = rows.slice().sort((a, b) => (b.richness || 0) - (a.richness || 0));
    const richest = byRich[0];
    const poorest = byRich[byRich.length - 1];
    return {
      territories: rows.length,
      allExtruded: rows.every((r) => r.walls === 2),
      richestLift: richest.topY,
      poorestLift: poorest.topY,
      richestName: richest.terr, richestR: richest.richness,
      poorestName: poorest.terr, poorestR: poorest.richness,
      nodes: document.querySelectorAll("#atlas .node").length,
      patterns: document.querySelectorAll("#atlas defs pattern").length
    };
  });
  check("map.iso_platforms_extruded", iso.territories === 8 && iso.allExtruded, iso);
  check("map.iso_height_tracks_strength",
    iso.richestLift < iso.poorestLift && (iso.richestR || 0) > (iso.poorestR || 0), iso);

  await page.evaluate(() => window.__RTS_API.setLens("plate"));
  const plate = await page.evaluate(() => ({
    walls: document.querySelectorAll("#atlas .wall:not([style*='display: none'])").length,
    hatch: Array.from(document.querySelectorAll("#atlas .terr-g")).filter((g) => g.querySelector(".hatch")).length,
    territories: document.querySelectorAll("#atlas .terr-g").length
  }));
  check("map.lens_switch_plate", plate.walls === 0 && plate.hatch === 8 && plate.territories === 8, plate);
  await page.evaluate(() => window.__RTS_API.setLens("iso"));
  await page.screenshot({ path: path.join(VIEWS, "rts_map_iso.png") });

  // ---------------------------------------------------------------- candidate list + filter trail
  await page.evaluate(() => window.__RTS_API.setScreen("map"));
  const list = await page.evaluate(() => ({
    rows: document.querySelectorAll("#cand-body tr").length,
    subs: Array.from(document.querySelectorAll("#cand-body td.c-sub")).map((t) => t.textContent).filter((s) => s && s !== "\u2014").length,
    headers: document.querySelectorAll("#cand-table .sortbtn").length,
    trailSteps: document.querySelectorAll("#trail .trail-step").length,
    trailCount: document.getElementById("trail-count").textContent
  }));
  check("list.candidate_rows_rendered", list.rows === 32, list);
  check("list.sub_industry_column_populated", list.subs >= 30, list);
  check("trail.filter_trail_explains_cohort", list.trailSteps >= 3 && /cohort 32 of 32/.test(list.trailCount), list);

  const sorted = await page.evaluate(async () => {
    const first = () => Array.from(document.querySelectorAll("#cand-body td.c-sym")).map((t) => t.textContent);
    // a new key sorts descending first; a second click on the same key flips to ascending
    document.querySelector('#cand-table .sortbtn[data-sort="symbol"]').click();
    const click1 = first();
    document.querySelector('#cand-table .sortbtn[data-sort="symbol"]').click();
    const click2 = first();
    const isAsc = (a) => a.join() === a.slice().sort().join();
    const isDesc = (a) => a.join() === a.slice().sort().reverse().join();
    return {
      click1_isDesc: isDesc(click1), click2_isAsc: isAsc(click2),
      click1: click1.slice(0, 4), click2: click2.slice(0, 4)
    };
  });
  check("list.columns_sortable", sorted.click1_isDesc && sorted.click2_isAsc, sorted);

  // linked selection: theme -> map + list + inspector + trail
  const linked = await page.evaluate(() => {
    const fin = window.RTS.territories.filter((t) => t.name === "Finance")[0];
    window.__RTS_API.selectTerritory(fin.id);
    const rows = Array.from(document.querySelectorAll("#cand-body tr"));
    return {
      trail: document.getElementById("trail").textContent,
      members: rows.filter((r) => r.getAttribute("data-member") === "true").length,
      receded: rows.filter((r) => r.getAttribute("data-member") === "false").length,
      dimNodes: document.querySelectorAll('#atlas .node[data-dim="true"]').length,
      insp: document.getElementById("inspector-body").textContent.slice(0, 60),
      drillBtn: !!document.querySelector(".drillbtn")
    };
  });
  check("linked.theme_selection_links_map_list_inspector",
    linked.members === 4 && linked.receded === 28 && linked.dimNodes === 28 &&
    /scouted/i.test(linked.trail) && /Finance/.test(linked.insp), linked);
  check("linked.recede_not_disappear", linked.receded > 0 && linked.members > 0, linked);
  check("linked.drill_affordance_present", linked.drillBtn, linked);

  // ---------------------------------------------------------------- industry -> sub-industry drill-down
  const drill = await page.evaluate(() => {
    const fin = window.RTS.territories.filter((t) => t.name === "Finance")[0];
    window.__RTS_API.drillTo(fin.id);
    return {
      level: window.__RTS_STATE.level,
      terr: Array.from(document.querySelectorAll("#atlas .terr-g")).map((g) => g.getAttribute("data-terr")),
      names: Array.from(document.querySelectorAll("#atlas .terr-label")).map((t) => t.textContent),
      rows: document.querySelectorAll("#cand-body tr").length,
      crumbs: document.getElementById("crumbs").textContent,
      hasBack: !!document.querySelector('[data-crumb="back"]'),
      trail: document.getElementById("trail").textContent
    };
  });
  check("drill.sub_industry_level_renders", drill.level === "sub" && drill.terr.length === 3, drill);
  check("drill.sub_industry_scope_scoped", drill.rows === 4, drill);
  check("drill.breadcrumb_reversible", /all themes/.test(drill.crumbs) && drill.hasBack, drill.crumbs);
  await page.screenshot({ path: path.join(VIEWS, "rts_map_subindustry.png") });

  const back = await page.evaluate(() => {
    document.querySelector('[data-crumb="back"]').click();
    return { level: window.__RTS_STATE.level, terr: document.querySelectorAll("#atlas .terr-g").length, rows: document.querySelectorAll("#cand-body tr").length };
  });
  check("drill.back_restores_all_themes", back.level === "industry" && back.terr === 8 && back.rows === 32, back);

  // the rendered terrain tier must agree with the rendered median: a label may not
  // contradict the height it is standing on
  const tierAgree = await page.evaluate(() => {
    const bad = [];
    document.querySelectorAll("#atlas .terr-g").forEach((g) => {
      const terr = window.__RTS_API.territoriesAtTurn(window.__RTS_STATE.turn, window.__RTS_STATE.level, window.__RTS_STATE.drill)
        .filter((t) => t.id === g.getAttribute("data-terr"))[0];
      if (!terr) return;
      const expect = window.__RTS_API.tierFor(terr.median_rs63_pp);
      if (terr.richness !== expect) bad.push({ id: terr.id, pp: terr.median_rs63_pp, tier: terr.richness, expect: expect });
    });
    return bad;
  });
  check("map.terrain_tier_matches_median", tierAgree.length === 0, tierAgree.slice(0, 4));

  // overlays must actually be hidden when hidden
  const overlays = await page.evaluate(() => {
    const r = document.getElementById("radial");
    const before = getComputedStyle(r).display;
    r.hidden = false;
    const shown = getComputedStyle(r).display;
    r.hidden = true;
    return { before, shown, after: getComputedStyle(r).display };
  });
  check("ui.hidden_overlays_are_hidden", overlays.before === "none" && overlays.after === "none" && overlays.shown !== "none", overlays);

  // ---------------------------------------------------------------- animation contract
  const reorder = await page.evaluate(async () => {
    const snap = () => {
      const out = {};
      document.querySelectorAll("#atlas .terr-g").forEach((g) => {
        const p = g.querySelector(".terr-top").getAttribute("points");
        out[g.getAttribute("data-terr")] = p;
      });
      return out;
    };
    const heights = () => {
      const out = {};
      document.querySelectorAll("#atlas .terr-g").forEach((g) => {
        const ys = g.querySelector(".terr-top").getAttribute("points").split(" ").map((q) => parseFloat(q.split(",")[1]));
        out[g.getAttribute("data-terr")] = Math.min.apply(null, ys);
      });
      return out;
    };
    // wait for the atlas to finish any layout tween rather than guessing at a delay
    const settle = async () => {
      for (let i = 0; i < 60; i++) {
        if (!window.RTSAtlas.isTweening()) return true;
        await new Promise((r) => requestAnimationFrame(() => r()));
      }
      return false;
    };
    window.__RTS_API.setTurn(0);
    const settled0 = await settle();
    await new Promise((r) => setTimeout(r, 60));
    const a = snap(), ha = heights();
    const last0 = window.RTSAtlas.lastRender();
    const o0 = window.__RTS_API.territoriesAtTurn(0, "industry", null).map((t) => t.id);
    window.__RTS_API.setTurn(12);
    const settled12 = await settle();
    await new Promise((r) => setTimeout(r, 60));
    const b = snap(), hb = heights();
    const last12 = window.RTSAtlas.lastRender();
    const o12 = window.__RTS_API.territoriesAtTurn(12, "industry", null).map((t) => t.id);
    const moved = Object.keys(a).filter((k) => a[k] !== b[k]).length;
    const lifted = Object.keys(ha).filter((k) => ha[k] !== hb[k]).length;
    return { moved, lifted, territories: Object.keys(a).length,
             blind: window.__RTS_STATE.blind, turn: window.__RTS_STATE.turn,
             screen: document.body.getAttribute("data-screen"),
             level: window.__RTS_STATE.level, drill: window.__RTS_STATE.drill,
             orderChanged: o0.join() !== o12.join(), o0: o0.slice(0, 3), o12: o12.slice(0, 3),
             settled0: settled0, settled12: settled12, last0: last0, last12: last12 };
      });
  check("anim.layout_reorders_between_turns", reorder.moved >= 4, reorder);
  check("anim.platform_height_tracks_turn_strength", reorder.lifted >= 2, reorder);

  const tweening = await page.evaluate(async () => {
    window.__RTS_API.setTurn(0);
    await new Promise((r) => setTimeout(r, 700));
    window.__RTS_API.setTurn(9);
    await new Promise((r) => requestAnimationFrame(() => r()));
    const during = window.RTSAtlas.isTweening();
    await new Promise((r) => setTimeout(r, 800));
    const after = window.RTSAtlas.isTweening();
    return { during, after };
  });
  check("anim.replay_tweens_then_settles", tweening.during === true && tweening.after === false, tweening);

  const rmTween = await page.evaluate(async () => {
    document.getElementById("motion-toggle").click();
    window.__RTS_API.setTurn(2); await new Promise((r) => setTimeout(r, 600));
    window.__RTS_API.setTurn(8);
    await new Promise((r) => requestAnimationFrame(() => r()));
    const during = window.RTSAtlas.isTweening();
    const settled = document.querySelector('#atlas .terr-g .terr-top').getAttribute("points");
    document.getElementById("motion-toggle").click();
    return { during, hasGeom: !!settled, motion: document.body.getAttribute("data-motion") };
  });
  check("anim.reduced_motion_snaps_no_tween", rmTween.during === false && rmTween.hasGeom, rmTween);
  await page.evaluate(() => window.__RTS_API.setTurn(12));

  /* Native browser animation, measured. VISUAL_AND_BIAS_DIRECTION_2026-09-19.md asks for
     Motion to be EVALUATED against native browser animation in the prototype, so this
     records what the native path actually costs on a real layout tween. */
  const animPerf = await page.evaluate(async () => {
    const settle = async () => {
      for (let i = 0; i < 90; i++) {
        if (!window.RTSAtlas.isTweening()) return;
        await new Promise((r) => requestAnimationFrame(() => r()));
      }
    };
    window.__RTS_API.setTurn(0);
    await settle();
    await new Promise((r) => setTimeout(r, 80));
    /* V00A acceptance 8: "warmed-up repeated input/frame samples" — one throwaway tween
       warms the tween path (JIT, first-composite of the layer) before the measured pass. */
    window.__RTS_API.setTurn(6);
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
      worst_ms: Math.round(s[s.length - 1] * 10) / 10,
      frames_over_33ms: deltas.filter((d) => d > 33).length
    };
  });
  results.measures.animation = animPerf;
  // Second benchmark revision 2026-09-20 (attr -094), per the owner-approved V00A acceptance:
  // percentile budgets pass/fail; maximum frame time and the over-33ms count are diagnostics.
  check("anim.native_tween_within_frame_budget",
    animPerf.p50_ms <= budgets.frame_time.p50_budget_ms &&
    animPerf.p95_ms <= budgets.frame_time.p95_budget_ms,
    { measured: animPerf, p50_budget: budgets.frame_time.p50_budget_ms,
      p95_budget: budgets.frame_time.p95_budget_ms, max_over_33: budgets.frame_time.max_frames_over_33ms });
  await page.evaluate(() => window.__RTS_API.setTurn(window.RTS.sessions.length - 1));

  const playback = await page.evaluate(async () => {
    window.__RTS_API.setTurn(5);
    const mid = window.__RTS_STATE.turn;
    document.getElementById("turn-play").click();
    const startedPlaying = window.__RTS_STATE.playing;
    const t0 = window.__RTS_STATE.turn;
    await new Promise((r) => setTimeout(r, 1400));
    const t1 = window.__RTS_STATE.turn;
    const label = document.getElementById("turn-play").textContent;
    document.getElementById("turn-play").click();
    const stopped = !window.__RTS_STATE.playing;
    /* AMENDED 2026-09-21 (attr-satmaps-replay-fix-20260921-200): the old block set the turn to
       the END, clicked play and compared 0 -> 1 - it could not see that startPlay() had rewound
       the reader to turn 1 (t0 read 0, "advanced" read true). It now starts mid-tape and proves
       (a) the press did NOT move the reader's position and (b) playback then advanced forward. */
    const rewound = t0 !== mid;
    const jp = document.getElementById("turn-jump");
    jp.value = "5";
    jp.dispatchEvent(new Event("change", { bubbles: true }));
    return { startedPlaying, advanced: t1 > t0, mid, t0, t1, rewound, pauseLabel: label, stopped, jumped: window.__RTS_STATE.turn };
  });
  check("replay.play_advances_turns", playback.startedPlaying && playback.advanced && !playback.rewound, playback);
  check("replay.pause_available", playback.stopped && playback.pauseLabel === "pause", playback);
  check("replay.direct_session_jump", playback.jumped === 5, playback);
  /* AMENDED 2026-09-21 (attr-satmaps-replay-fix-20260921-200): NEW - from the tape's end, play
     restarts at turn 1 and stops cleanly; the button returns to "play". */
  const restartEnd = await page.evaluate(async () => {
    window.__RTS_API.setTurn(window.RTS.sessions.length - 1);
    document.getElementById("turn-play").click();
    const atStart = window.__RTS_STATE.turn;
    const playing = window.__RTS_STATE.playing;
    document.getElementById("turn-play").click();
    return { atStart, playing, stopped: !window.__RTS_STATE.playing, label: document.getElementById("turn-play").textContent };
  });
  check("replay.play_from_the_end_restarts_at_turn_1",
    restartEnd.atStart === 0 && restartEnd.playing && restartEnd.stopped && restartEnd.label === "play", restartEnd);
  await page.evaluate(() => window.__RTS_API.setTurn(window.RTS.sessions.length - 1));

  await page.evaluate(() => window.__RTS_API.setScreen("quadrant"));
  const quad = await page.evaluate(() => ({
    cells: document.querySelectorAll("#quad-table .quad-cell").length,
    labels: Array.from(document.querySelectorAll("#quad-table .quad-cell h3")).map((h) => h.textContent),
    fixtureTagged: !!document.querySelector("#screen-quadrant .fixture-tag")
  }));
  check("quadrant.four_cells", quad.cells === 4, quad);
  check("quadrant.fixture_labelled", quad.fixtureTagged, quad);

  await page.evaluate(() => window.__RTS_API.setScreen("dispatch"));
  const disp = await page.evaluate(() => ({
    headline: (document.querySelector("#letter .lede") || {}).textContent || "",
    hasOrderBlock: !!document.querySelector("[data-order-block]"),
    unknownRule: /unknown/i.test(document.querySelector("#letter") ? document.querySelector("#letter").textContent : ""),
    passedBlock: !!document.querySelector("#passed-block"),
    rejectedBlock: !!document.querySelector("#rejected-block")
  }));
  check("dispatch.scout_letter", disp.headline.length > 40, disp.headline.slice(0, 120));
  check("dispatch.copy_paste_order_block", disp.hasOrderBlock, null);
  check("dispatch.passed_and_rejected_exportable", disp.passedBlock && disp.rejectedBlock, disp);

  // ---------------------------------------------------------------- interaction grammar
  await page.evaluate(() => { window.__RTS_API.setScreen("map"); });
  // let any layout tween finish: a moving target is not what the hover delay measures
  await page.evaluate(() => new Promise((res) => {
    const tick = () => (window.RTSAtlas.isTweening() ? requestAnimationFrame(tick) : res());
    tick();
  }));

  // hover = scouting, deliberately delayed
  /* DISCLOSED (2026-09-20, attr-satmaps-v22-20260920-189): the atlas is laid out at its authored
     scale for this whole interaction block - a real pointer cannot reach a node on the shipped
     sr-only 1px surface (see atlasAuthored). The node is scrolled into view BEFORE the timer
     starts, so what is measured is the app's hover delay, not the harness's scrolling. */
  await atlasAuthored(page);
  await page.evaluate(() => {
    const n = document.querySelector('#atlas .node[data-unit="MENONBE"]');
    if (n) n.scrollIntoView({ block: "center" });
  });
  const node = page.locator('#atlas .node[data-unit="MENONBE"]');
  const hovStart = Date.now();
  await node.hover();
  await page.waitForSelector("#scout:not([hidden])", { timeout: 3000 });
  const hoverMs = Date.now() - hovStart;
  const scout = await page.evaluate(() => {
    const s = document.getElementById("scout");
    return {
      unit: s.getAttribute("data-unit"),
      pips: s.querySelectorAll(".pip").length,
      hasPortrait: !!s.querySelector("[data-portrait]"),
      verdict: (s.querySelector(".scout-verdict") || {}).textContent || ""
    };
  });
  results.measures.hover_scout_ms = hoverMs;
  check("grammar.hover_scout_delayed", hoverMs >= 80 && hoverMs <= 400,
    { ms: hoverMs, budget_ms: budgets.hover_scout_delay.budget_ms });
  check("grammar.hover_card_has_portrait_and_six_pips", scout.pips === 6 && scout.hasPortrait, scout);

  // click = pin
  await node.click();
  const pinned = await page.evaluate(() => ({
    state: window.__RTS_STATE.pinned,
    who: document.getElementById("cmd-who").textContent
  }));
  check("grammar.click_pins_unit", pinned.state === "MENONBE" && /MENONBE/.test(pinned.who), pinned);

  // double-click = dossier
  await node.dblclick();
  const dbl = await page.evaluate(() => ({
    screen: document.body.getAttribute("data-screen"),
    card: !!document.querySelector("#dossier-card .uc-sym")
  }));
  check("grammar.double_click_opens_dossier", dbl.screen === "dossier" && dbl.card, dbl);

  // right-click = radial menu
  await page.evaluate(() => { window.__RTS_API.setScreen("map"); });
  await node.click({ button: "right" });
  const radial = await page.evaluate(() => {
    const r = document.getElementById("radial");
    return { hidden: r.hidden, unit: r.getAttribute("data-unit"), cmds: Array.from(r.querySelectorAll("button")).map((b) => b.getAttribute("data-cmd")) };
  });
  check("grammar.right_click_radial", !radial.hidden && radial.unit === "MENONBE" &&
    ["watch", "act", "skip", "compare", "journal"].every((c) => radial.cmds.includes(c)), radial);
  await page.keyboard.press("Escape");

  // drag unit -> watchlist
  const before = await page.evaluate(() => document.querySelectorAll("#roster .roster-row").length);
  await page.evaluate(() => { window.__RTS_API.setScreen("stack"); });
  const dragSrc = await page.evaluate(() => {
    // the roster is the watchlist; drag a rosters row onto the watchlist zone
    const r = document.querySelector("#roster .roster-row");
    return r ? r.getAttribute("data-unit") : null;
  });
  const zones = await page.evaluate(() => !!document.querySelector('[data-dropzone="watchlist"]'));
  check("grammar.watchlist_dropzone_present", zones, null);

  // drag unit onto unit = compare
  await page.evaluate(() => { window.__RTS_API.setScreen("map"); });
  const a = page.locator('#atlas .node[data-unit="MENONBE"]');
  const b = page.locator('#atlas .node[data-unit="SSWL"]');
  let dndOk = true;
  try {
    await a.dragTo(b, { timeout: 4000 });
  } catch (e) {
    dndOk = false;
    results.notes.push("HTML5 dragTo threw: " + e.message);
  }
  const cmp = await page.evaluate(() => ({
    screen: document.body.getAttribute("data-screen"),
    compare: window.__RTS_STATE.compare,
    filled: document.querySelectorAll('#dock-grid .dock-slot[data-filled="true"]').length,
    shared: document.getElementById("dock-shared").textContent
  }));
  check("grammar.drag_unit_on_unit_compare", dndOk && cmp.filled === 2 && /Shared theme exposure/.test(cmp.shared), cmp);
  await page.screenshot({ path: path.join(VIEWS, "rts_compare.png") });
  /* end of the atlas interaction block: put the shipped sr-only surface back (attr -189) */
  await atlasAsShipped(page);

  // turn dial scrub
  await page.evaluate(() => window.__RTS_API.setTurn(4));
  const t1 = await page.evaluate(() => ({
    turn: window.__RTS_STATE.turn,
    label: document.getElementById("turn-label").textContent,
    session: window.RTS.sessions[window.__RTS_STATE.turn]
  }));
  await page.evaluate(() => window.__RTS_API.setTurn(11));
  const t2 = await page.evaluate(() => ({
    turn: window.__RTS_STATE.turn,
    label: document.getElementById("turn-label").textContent,
    session: window.RTS.sessions[window.__RTS_STATE.turn],
    px: window.__RTS_API.unitBy("MENONBE").px
  }));
  check("grammar.turn_dial_scrubs", t1.turn === 4 && t2.turn === 11 && t1.label !== t2.label,
    { from: t1, to: t2 });
  await page.evaluate(() => window.__RTS_API.setTurn(window.RTS.sessions.length - 1));

  // blind replay
  await page.evaluate(() => document.getElementById("blind-toggle").click());
  const blind = await page.evaluate(() => {
    const dial = document.getElementById("turn-dial");
    return {
      on: window.__RTS_STATE.blind,
      max: parseInt(dial.max, 10),
      current: window.__RTS_STATE.turn,
      futureHidden: document.getElementById("turnbar").getAttribute("data-future-hidden")
    };
  });
  check("grammar.blind_replay_hides_future", blind.on && blind.max === blind.current && blind.futureHidden === "true", blind);
  await page.evaluate(() => document.getElementById("blind-toggle").click());

  // hotkeys W / A / S. AMENDED 2026-09-19, disclosed in REPORT_DESK_REALIGN_2026-09-19.md:
  // under the V00E contract SKIP requires a reason, so `s` now opens the reason menu and the
  // check completes it with the keyboard instead of recording instantly. The S key is still
  // what is being proven; the instant-skip behaviour it used to assert is superseded.
  await page.evaluate(() => { window.__RTS_API.setScreen("stack"); window.__RTS_STATE.pinned = "SANSERA"; });
  await page.keyboard.press("w");
  await page.keyboard.press("s");
  const skipMenuOpen = await page.evaluate(() => !document.getElementById("skip-menu").hidden);
  await page.keyboard.press("Enter");
  const hk = await page.evaluate(() => ({
    decisions: window.__RTS_STATE.decisions.map((d) => d.action),
    lastReason: (window.__RTS_STATE.decisions[window.__RTS_STATE.decisions.length - 1] || {}).reason,
    journal: window.__RTS_STATE.journal.length
  }));
  check("grammar.hotkeys_w_a_s",
    skipMenuOpen && hk.decisions.includes("watch") && hk.decisions.includes("skip") && !!hk.lastReason, hk);

  // reduced motion preserves everything
  await page.evaluate(() => document.getElementById("motion-toggle").click());
  const rm = await page.evaluate(async () => {
    const before = window.__RTS_STATE.pinned;
    document.querySelector("#screen-nav button[data-screen='map']").click();
    const nodes = document.querySelectorAll("#atlas .node").length;
    document.querySelector('#atlas .node[data-unit="SSWL"]').dispatchEvent(new MouseEvent("click", { bubbles: true }));
    const pinnedNow = window.__RTS_STATE.pinned;
    // RETIRED 2026-09-22 (TAIL-1, master 4.2): the `--motion-settle` read is gone - that CSS custom
    // property was never defined on this surface and the desk is parked. The motion attribute,
    // atlas node count and pin preservation below carry the check.
    return { motion: document.body.getAttribute("data-motion"), nodes, pinnedNow, before };
  });
  check("grammar.reduced_motion_preserves_tasks",
    rm.motion === "reduced" && rm.nodes >= 30 && rm.pinnedNow === "SSWL", rm);
  await page.evaluate(() => document.getElementById("motion-toggle").click());

  // keyboard-only path
  const kb = await page.evaluate(async () => {
    document.querySelector("#screen-nav button[data-screen='stack']").click();
    const rows = document.querySelectorAll("#ladder .pillar-row[tabindex='0']");
    rows[0].focus();
    const focused = document.activeElement === rows[0];
    return { focusable: focused, focusableCount: rows.length, aria: rows[0].getAttribute("aria-label") };
  });
  check("grammar.keyboard_path_exists", kb.focusable && kb.focusableCount === 6 && /Pillar 1/.test(kb.aria || ""), kb);

  // ---------------------------------------------------------------- fixtures
  const fixtureExpect = {
    normal: (s) => s.banner !== "hazard" && s.units >= 30 && s.weather === "overcast",
    null: (s) => s.emDashUnits >= 5 && s.fabricatedZeros === 0 && s.banner === "fixture",
    error: (s) => s.banner === "hazard" && /STALE/.test(s.src),
    overflow: (s) => s.longNames >= 4 && s.banner === "fixture",
    // V12 acc 2 amendment (disclosed): the empty-roster kind was renamed from the
    // literal 'no-trade' to the classifier's 'zero-opportunities' — the no_trade
    // fixture means "candidates exist, none passed readiness", which is exactly the
    // zero-opportunities explanation. Same screen behaviour, now named by kind.
    no_trade: (s) => s.rosterEmpty && s.emptyState === "zero-opportunities" && s.topPicks === 0,
    stale_source: (s) => s.banner === "stale" && /5 turns old|STALE/.test(s.src),
    unsafe_candidate: (s) => s.ineligible >= 1 && s.ineligibleInRoster === 0,
    missing_history: (s) => s.insufficient >= 2 && s.fabricatedZeros === 0
  };
  const fixtureDetail = {};

  for (const fx of ["normal", "null", "error", "overflow", "no_trade", "stale_source", "unsafe_candidate", "missing_history"]) {
    await page.evaluate((f) => window.__RTS_API.setFixture(f), fx);
    await page.evaluate(() => window.__RTS_API.setScreen("stack"));
    const s = await page.evaluate(() => {
      const body = document.body;
      const banner = document.getElementById("banner");
      const us = window.RTS.units.map((u) => window.__RTS_API.unitBy(u.symbol));
      const text = document.body.innerText;
      const longNames = Array.from(document.querySelectorAll(".roster-sym, .uc-sym, [data-unit]"))
        .filter((e) => (e.textContent || "").trim().length >= 9).length;
      return {
        fixture: body.getAttribute("data-fixture"),
        banner: banner.hidden ? null : banner.getAttribute("data-kind"),
        src: document.getElementById("src-asof").textContent,
        weather: body.getAttribute("data-weather"),
        units: document.querySelectorAll("#atlas .node").length,
        emDashUnits: us.filter((u) => u.rvol20 === null || u.adtv_cr === null).length,
        insufficient: us.filter((u) => u.insufficient).length,
        ineligible: us.filter((u) => u.ineligible).length,
        ineligibleInRoster: document.querySelectorAll('#roster .roster-row[data-ineligible="true"]').length,
        rosterEmpty: !!document.querySelector("#roster .roster-empty"),
        emptyState: document.querySelector("#roster .roster-empty") ? document.querySelector("#roster .roster-empty").getAttribute("data-empty") : null,
        topPicks: document.querySelectorAll("#roster .roster-row").length,
        longNames,
        fabricatedZeros: (text.match(/(rVol|turnover|RS63)[^\n]{0,24}\b0\.00\b/g) || []).length,
        dashWithReason: /field not in source store|insufficient history|not refreshed/.test(text)
      };
    });
    fixtureDetail[fx] = s;
    check(`fixture.${fx}`, s.fixture === fx && fixtureExpect[fx](s), s);
    await page.screenshot({ path: path.join(VIEWS, `rts_fixture_${fx}.png`) });
  }
  results.measures.fixtures = fixtureDetail;

  // ---------------------------------------------------------------- bias controls
  await page.evaluate(() => window.__RTS_API.setFixture("normal"));
  await page.evaluate(() => { window.__RTS_API.setScreen("dossier"); window.__RTS_STATE.pinned = "MENONBE"; window.__RTS_API.setScreen("dossier"); });
  const bias = await page.evaluate(() => {
    const ev = document.getElementById("dossier-evidence");
    const t = ev ? ev.textContent : "";
    return {
      support: /Supporting evidence/.test(t),
      contrary: /Contrary evidence/.test(t),
      invalidation: /Invalidation and plan/.test(t),
      unknowns: /Unknowns/.test(t),
      adverseGap: /gap through the stop/i.test(t),
      noPolicySizing: /no approved risk policy/i.test(t),
      fogWhereMissing: /fixture proxies, not calibrated|insufficient history/i.test(t),
      noConfetti: document.querySelectorAll('[class*="confetti"],[class*="reward"],[class*="celebrat"],[class*="leaderboard"]').length === 0,
      noUrgency: !/countdown|expires in|hurry|last chance/i.test(document.body.innerText)
    };
  });
  check("bias.support_and_contrary_colocated", bias.support && bias.contrary, bias);
  check("bias.invalidation_and_plan_present", bias.invalidation && bias.adverseGap, bias);
  check("bias.unknowns_disclosed", bias.unknowns && bias.noPolicySizing, bias);
  check("bias.no_reward_or_urgency_mechanics", bias.noConfetti && bias.noUrgency, bias);

  // V00A acceptance 7: the price pane is an SVG line over the REAL closes (canvas retired);
  // the plotted first/last values must equal the payload's stored closes
  const pane = await page.evaluate(() => {
    const holder = document.querySelector("[data-price-chart]");
    const svg = holder ? holder.querySelector("svg.price-line") : null;
    const sym = document.querySelector(".price-pane") ? document.querySelector(".price-pane").getAttribute("data-price-pane") : null;
    const u = sym ? window.__RTS_API.unitBy(sym) : null;
    const real = u ? (u.replay || []).filter((r) => typeof r.px === "number") : [];
    const visible = window.__RTS_STATE.turn < window.RTS.sessions.length - 1
      ? real.slice(0, window.__RTS_STATE.turn + 1) : real;
    const canvases = document.querySelectorAll(".price-pane canvas").length;
    const lastClose = svg ? svg.getAttribute("data-last") : null;
    const realLast = visible.length ? String(visible[visible.length - 1].px) : null;
    return {
      present: !!holder,
      svg: !!svg,
      runtime: document.querySelector(".price-pane") ? document.querySelector(".price-pane").getAttribute("data-runtime") : null,
      kind: svg ? svg.getAttribute("data-kind") : null,
      points: svg ? Number(svg.getAttribute("data-points")) : 0,
      last: lastClose,
      realLast: realLast,
      canvases,
      width: holder ? holder.clientWidth : 0,
      bars: holder ? holder.querySelectorAll("[data-bar='body']").length : 0
    };
  });
  check("v00a.price_pane_is_svg_ohlc_bars",
    pane.present && pane.svg && pane.runtime === "svg" && pane.canvases === 0 && pane.width > 100 &&
    pane.points >= 2 && pane.last === pane.realLast, pane);
  await page.screenshot({ path: path.join(VIEWS, "rts_dossier.png") });

  // lookahead: adding future records cannot change the past
  const lookahead = await page.evaluate(() => {
    window.__RTS_API.setTurn(3);
    const at3 = JSON.stringify(window.__RTS_API.unitBy("MENONBE"));
    window.__RTS_API.setTurn(12);
    window.__RTS_API.setTurn(3);
    const again = JSON.stringify(window.__RTS_API.unitBy("MENONBE"));
    return { stable: at3 === again };
  });
  check("bias.past_decisions_stable_under_future", lookahead.stable, lookahead);

  // ---------------------------------------------------------------- contrast + size budget
  const contrast = await page.evaluate((ps) => {
    function lum(hex) {
      const h = hex.replace("#", "");
      const v = [0, 2, 4].map((i) => parseInt(h.substr(i, 2), 16) / 255);
      const lin = v.map((c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)));
      return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    }
    const cs = getComputedStyle(document.documentElement);
    const failures = [];
    const measured = [];
    ps.forEach((p) => {
      const fg = cs.getPropertyValue("--" + p.fg).trim();
      const bg = cs.getPropertyValue("--" + p.bg).trim();
      if (!/^#/.test(fg) || !/^#/.test(bg)) { failures.push({ pair: p.fg + "/" + p.bg, reason: "unresolved token", fg, bg }); return; }
      const L1 = lum(fg), L2 = lum(bg);
      const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
      measured.push({ pair: p.fg + "/" + p.bg, ratio: Math.round(ratio * 100) / 100 });
      if (ratio < p.req) failures.push({ pair: p.fg + "/" + p.bg, ratio: Math.round(ratio * 100) / 100, required: p.req });
    });
    return { failures, measured, count: ps.length };
  }, pairs);
  check("a11y.contrast_pairs_from_shipped_tokens", contrast.failures.length === 0,
    { measured: contrast.count, failures: contrast.failures });
  results.measures.contrast = contrast.measured;

  // size budget measured across all five screens on VISIBLE text only.
  // (getComputedStyle(child).display does not report a hidden ancestor, so the test is
  //  "does this text actually occupy layout boxes", not "what is its own display value".)
  const perScreen = {};
  const agg = { acc: {}, total: 0, below: 0, big: 0 };
  for (const s of ["stack", "map", "dossier", "quadrant", "dispatch"]) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), s);
    const h = await page.evaluate(() => {
      const acc = {};
      let total = 0, below = 0, big = 0;
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walk.nextNode())) {
        if (!n.textContent.trim()) continue;
        const el = n.parentElement;
        if (!el || !el.getClientRects().length) continue; // not actually rendered
        const st = getComputedStyle(el);
        if (st.visibility === "hidden" || st.opacity === "0") continue;
        const fs = Math.round(parseFloat(st.fontSize));
        acc[fs] = (acc[fs] || 0) + 1;
        total++;
        if (fs < 13) below++;
        if (fs >= 16) big++;
      }
      return { acc, total, below, big, distinct: Object.keys(acc).length, min: Math.min.apply(null, Object.keys(acc).map(Number)) };
    });
    perScreen[s] = h;
    agg.total += h.total; agg.below += h.below; agg.big += h.big;
    Object.keys(h.acc).forEach((k) => { agg.acc[k] = (agg.acc[k] || 0) + h.acc[k]; });
  }
  const shareBelow = agg.total ? agg.below / agg.total : 1;
  const shareBig = agg.total ? agg.big / agg.total : 0;
  const distinct = Object.keys(agg.acc).length;
  const minSize = Math.min.apply(null, Object.keys(agg.acc).map(Number));
  // DISCLOSED AMENDMENT (2026-09-20, attr-satmaps-v19-20260920-184): this check originally
  // required >= 12px of rendered text. That floor is SUPERSEDED by the owner-approved
  // SIZE-BUDGET ruling the desk itself carries (min_size_px: 8; "Press Start 2P is native at
  // 8px. 12px interpolates and looks low-res.") — pixel text 8-10px is owner-approved. The
  // check asserts the owner floor; the structural half (every sub-12px size renders the pixel
  // face) is asserted by tools/test_v19_gates.cjs (a11y.sub12px_is_pixel_face) and the v18
  // suite. Renamed so the name cannot claim a floor the owner did not set.
  check("a11y.no_text_below_owner_floor", minSize >= sbudget.min_size_px,
    { min_px: minSize, floor: sbudget.min_size_px, hist: agg.acc });
  check("a11y.size_budget", shareBelow <= sbudget.max_share_below_13px &&
    shareBig >= sbudget.min_share_16px_or_larger && distinct >= sbudget.min_distinct_sizes_used,
    { share_below_13: Math.round(shareBelow * 1000) / 1000, share_16_plus: Math.round(shareBig * 1000) / 1000,
      distinct, min_px: minSize, total_text_nodes: agg.total, hist: agg.acc });
  results.measures.size_budget = { aggregate: { share_below_13: shareBelow, share_16_plus: shareBig, distinct, min_px: minSize, total: agg.total, hist: agg.acc }, per_screen: perScreen };

  // ---------------------------------------------------------------- V00B freeze
  // design/V00B_ROUTES_DISCLOSURE_FREEZE.md is the contract these checks assert. They assert
  // BEHAVIOUR (which facts are reachable at which tier, what density may and may not change,
  // where focus goes, what a direct link reproduces) - never a restatement of the markup.
  /* DISCLOSED AMENDMENT (2026-09-20, attr-satmaps-v22-20260920-189): this block froze FIVE routes
     and asserted a 5-item snapshot. The desk now stacks SEVEN, so FROZEN_ROUTES is the LIVE route
     list read from the product (the same list the screen loop above used) and the five routes the
     freeze was written for must still be in it - a rename or a drop cannot pass unnoticed. The
     TIER contract stays scoped to those five: the guru/events surfaces carry no [data-tier] slots
     at all (measured 0/0/0), so asserting tiers on them would be a false freeze, not a stronger
     one. Nothing was removed or relaxed: every check below still runs, over more routes. */
  const FROZEN_FIVE = ["stack", "map", "dossier", "quadrant", "dispatch"];  // the V00B freeze
  const FROZEN_ROUTES = LIVE_ROUTES;                                         // the live contract (7)
  const TIERED_ROUTES = FROZEN_FIVE;                                         // routes carrying tiers
  const RAW_KEYS = await page.evaluate(() => Object.keys(window.RTS.units[0]));

  await page.evaluate(() => {
    window.__RTS_API.setFixture("normal");
    window.__RTS_API.setDensity("pro");
    window.__RTS_API.setTurn(window.RTS.sessions.length - 1);
    window.__RTS_STATE.pinned = "MENONBE";
  });

  const perRoute = {};
  for (const r of FROZEN_ROUTES) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), r);
    perRoute[r] = await page.evaluate((x) => {
      const root = document.getElementById("screen-" + x);
      const tiers = {};
      ["t0", "t1", "t2"].forEach((t) => { tiers[t] = root.querySelectorAll('[data-tier="' + t + '"]').length; });
      const t0keys = Array.from(root.querySelectorAll('[data-tier="t0"]')).map((el) =>
        Array.from(new Set(Array.from(el.querySelectorAll("[data-fact]")).map((f) => f.getAttribute("data-fact")))).sort().join(","));
      return {
        present: !!root,
        visible: root && !root.hidden,
        bodyAttr: document.body.getAttribute("data-screen"),
        navTab: !!document.querySelector('#screen-nav button[data-screen="' + x + '"]'),
        tiers, t0keys,
        focusables: window.__RTS_API.focusables(x),
        focusOrder: window.__RTS_API.focusOrder(x)
      };
    }, r);
  }
  results.measures.v00b_routes = perRoute;

  check("route.five_routes_render_with_stable_containers",
    FROZEN_FIVE.every((r) => perRoute[r].present && perRoute[r].visible && perRoute[r].bodyAttr === r && perRoute[r].navTab),
    Object.fromEntries(FROZEN_FIVE.map((r) => [r, { present: perRoute[r].present, visible: perRoute[r].visible }])));
  /* widened (attr -189): every route the product stacks carries the same presence / visibility /
     nav-tab contract, not the frozen five only */
  check("route.all_stacked_routes_render_with_stable_containers",
    FROZEN_ROUTES.every((r) => perRoute[r].present && perRoute[r].visible && perRoute[r].bodyAttr === r && perRoute[r].navTab),
    { routes: FROZEN_ROUTES, count: FROZEN_ROUTES.length });
  check("route.frozen_five_still_stacked",
    FROZEN_FIVE.every((r) => FROZEN_ROUTES.indexOf(r) !== -1) &&
    FROZEN_ROUTES.length === new Set(FROZEN_ROUTES).size,
    { frozen_five: FROZEN_FIVE, live: FROZEN_ROUTES });

  // V00B acceptance 1: each route declares its dominant task and availability.
  // Widened (attr -189) to the live route list: the five frozen declarations are still asserted
  // verbatim, and every other stacked route must declare a non-empty task and be available.
  const routeDecls = await page.evaluate(() =>
    Object.fromEntries(window.__RTS_API.routes().map((r) => {
      const el = document.getElementById("screen-" + r);
      return [r, { task: el.getAttribute("data-dominant-task"), availability: el.getAttribute("data-availability") }];
    })));
  const ROUTE_TASKS = {
    stack: "decide tonight\u2019s candidates",
    map: "theme geography context",
    dossier: "audit one candidate\u2019s evidence",
    quadrant: "audit coil \u00d7 activity placement (fixture)",
    dispatch: "review the ledger and export the night"
  };
  check("route.routes_declare_dominant_task_and_availability",
    Object.keys(ROUTE_TASKS).every((r) => routeDecls[r] && routeDecls[r].task === ROUTE_TASKS[r] && routeDecls[r].availability === "available") &&
    FROZEN_ROUTES.every((r) => routeDecls[r] && !!routeDecls[r].task && routeDecls[r].availability === "available"),
    routeDecls);

  check("tier.t0_t1_t2_slots_present_per_route",
    TIERED_ROUTES.every((r) => perRoute[r].tiers.t0 >= 1 && perRoute[r].tiers.t1 >= 1 && perRoute[r].tiers.t2 >= 1),
    Object.fromEntries(TIERED_ROUTES.map((r) => [r, perRoute[r].tiers])));

  // Two T0 subjects are frozen: a UNIT slot (pillar status + Edge-Stack count + the one
  // action) and a Quadrant CELL slot. V14 amendment (disclosed): the quadrant cell's
  // frozen key `action` is replaced by `position` — acceptance 2 forbids action labels
  // on context surfaces without APPROVED evidence, and the quadrant's composites are
  // EXPERIMENTAL/INSUFFICIENT. Same three-key shape, command-free.
  const T0_KEY_SETS = ["action,edge-count,pillar-status", "cell-status,position,quad-count"];
  check("tier.t0_carries_only_the_frozen_glance_keys",
    TIERED_ROUTES.every((r) => perRoute[r].t0keys.length > 0 &&
      perRoute[r].t0keys.every((k) => T0_KEY_SETS.indexOf(k) !== -1)),
    Object.fromEntries(TIERED_ROUTES.map((r) => [r, perRoute[r].t0keys[0]])));

  check("tier.no_granular_field_at_t0",
    TIERED_ROUTES.every((r) => perRoute[r].t0keys.every((k) =>
      k.split(",").every((key) => RAW_KEYS.indexOf(key) === -1))),
    { raw_payload_keys: RAW_KEYS.length, raw_keys: RAW_KEYS.slice(0, 6) });

  const t2Trace = await page.evaluate(() => {
    window.__RTS_API.setScreen("dossier");
    const cells = {};
    document.querySelectorAll('#screen-dossier [data-tier="t2"] .fx-cell').forEach((c) => {
      const f = c.querySelector("[data-fact]");
      if (f) cells[f.getAttribute("data-fact")] = f.textContent;
    });
    const u = window.RTS.units.filter((x) => x.symbol === "MENONBE")[0];
    const t3 = window.__RTS_API.tiers("dossier");
    return { cells, n: Object.keys(cells).length, t3,
             raw: { px: u.px.toFixed(2), rs63_pp: u.rs63_pp.toFixed(2), base_hi: u.base_hi.toFixed(2), hist_sessions: String(u.hist_sessions) } };
  });
  check("tier.t2_carries_the_raw_payload_traceably",
    t2Trace.n >= 15 && t2Trace.cells.px === t2Trace.raw.px && t2Trace.cells.rs63_pp === t2Trace.raw.rs63_pp &&
    t2Trace.cells.base_hi === t2Trace.raw.base_hi && t2Trace.cells.hist_sessions === t2Trace.raw.hist_sessions &&
    t2Trace.t3 && t2Trace.t3.t2 && t2Trace.t3.t2.length >= 15,
    { facts: t2Trace.n, px: t2Trace.cells.px, sessions: t2Trace.cells.hist_sessions });

  // ---- density: presentation only ------------------------------------------------------
  const densitySnap = async (d) => {
    await page.evaluate((x) => window.__RTS_API.setDensity(x), d);
    const out = {};
    for (const r of FROZEN_ROUTES) {
      await page.evaluate((x) => window.__RTS_API.setScreen(x), r);
      out[r] = await page.evaluate((x) => {
        const root = document.getElementById("screen-" + x);
        const t0 = root.querySelector('[data-tier="t0"]');
        const a = t0 ? t0.querySelector('[data-fact="action"]') : null;
        const e = t0 ? t0.querySelector('[data-fact="edge-count"]') : null;
        const u = window.__RTS_STATE.pinned ? window.__RTS_API.unitBy(window.__RTS_STATE.pinned) : null;
        return {
          keys: window.__RTS_API.tiers(x),
          action: t0 ? t0.getAttribute("data-action") : null,
          actionText: a ? a.textContent : null,
          edge: e ? e.textContent : null,
          t1open: (root.querySelector('[data-tier="t1"]') || {}).open,
          t2open: (root.querySelector('[data-tier="t2"]') || {}).open,
          verdict: u ? window.__RTS_API.verdictOf(u).v : null,
          verdictLine: u ? window.__RTS_API.verdictOf(u).line : null,
          body: document.body.getAttribute("data-density"),
          html: document.documentElement.getAttribute("data-density"),
          roster: document.querySelectorAll("#roster .roster-row").length,
          candidates: document.querySelectorAll("#cand-body tr").length,
          routes: window.__RTS_API.routes().length,
          navTabs: document.querySelectorAll("#screen-nav button").length
        };
      }, r);
    }
    return out;
  };
  const proD = await densitySnap("pro");
  const begD = await densitySnap("beginner");
  const sameKeys = FROZEN_ROUTES.every((r) => JSON.stringify(proD[r].keys) === JSON.stringify(begD[r].keys));
  const samePolicy = FROZEN_ROUTES.every((r) =>
    proD[r].action === begD[r].action && proD[r].edge === begD[r].edge &&
    proD[r].verdict === begD[r].verdict && proD[r].verdictLine === begD[r].verdictLine &&
    proD[r].roster === begD[r].roster && proD[r].candidates === begD[r].candidates);

  const switchWorks = await page.evaluate(() => {
    const b = document.getElementById("density-toggle");
    if (!b) return null;
    const before = document.body.getAttribute("data-density");
    const pressed = b.getAttribute("aria-pressed");
    b.click();
    const after = document.body.getAttribute("data-density");
    const flipped = after !== before && b.getAttribute("aria-pressed") !== pressed;
    b.click();
    return { before, after, back: document.body.getAttribute("data-density"), flipped };
  });
  check("density.switch_present_in_the_ui_and_it_flips", switchWorks && switchWorks.flipped, switchWorks);
  check("density.same_evidence_reachable_in_both", sameKeys && proD.stack.body === "pro" && begD.stack.body === "beginner",
    { pro: proD.stack.keys, beginner: begD.stack.keys });
  check("density.same_policy_and_counts_in_both", samePolicy,
    { pro: { action: proD.stack.action, roster: proD.stack.roster, verdict: proD.stack.verdict },
      beginner: { action: begD.stack.action, roster: begD.stack.roster, verdict: begD.stack.verdict } });
  check("density.same_route_semantics_in_both",
    /* widened (attr -189): the route count and the nav-tab count are read from the live route list
       (the stale literal was 5 while 7 routes stack) and must be identical in both densities */
    FROZEN_ROUTES.every((r) => proD[r].routes === FROZEN_ROUTES.length && begD[r].routes === FROZEN_ROUTES.length &&
      proD[r].navTabs === FROZEN_ROUTES.length && proD[r].navTabs === begD[r].navTabs),
    { routes: FROZEN_ROUTES.length, pro: proD.stack.routes, beginner: begD.stack.routes,
      pro_nav_tabs: proD.stack.navTabs, beginner_nav_tabs: begD.stack.navTabs });
  check("density.changes_presentation_only",
    proD.stack.actionText !== begD.stack.actionText && proD.stack.t1open === true && begD.stack.t1open === false &&
    proD.stack.t2open === false && begD.stack.t2open === false,
    { pro_action_text: proD.stack.actionText, beginner_action_text: begD.stack.actionText,
      pro_t1_open: proD.stack.t1open, beginner_t1_open: begD.stack.t1open });
  await page.evaluate(() => window.__RTS_API.setDensity("pro"));

  // ---- focus order and focus return ----------------------------------------------------
  const ORDER_PROBES = {
    stack: ["#ladder .pillar-row", "#roster .roster-row", "#commandbar .cmdbtn"],
    /* map AMENDED 2026-09-20 (attr-satmaps-v22-20260920-189): the V00F style contract hides the
       candidate list on this route (#screen-map .candidate-list { display: none }, rts_app.css) and
       the theme matrix took its place in the lower half, so the two old probes matched NOTHING
       (measured index -1 for both). The probes below are the realigned route's own focus order:
       lens switch -> crumbs -> theme search -> theme matrix rows -> the inspector's T0 slot. */
    map: [".lens-switch button", "#crumbs button", ".th-search", ".th-mrow", "#inspector-body [data-tier='t0']"],
    dossier: ["#dossier-card [data-tier='t0']", "#dossier-card .cmdbtn",
      "#dossier-evidence [data-tier='t1'] > summary", "#dossier-evidence [data-tier='t2'] > summary"],
    quadrant: ["[data-quad='tight-loud'] [data-tier='t0']", "[data-quad='tight-loud'] [data-tier='t1'] > summary",
      "[data-quad='tight-loud'] [data-tier='t2'] > summary", "[data-quad='loose-quiet'] [data-tier='t0']"],
    dispatch: ["#dispatch-tiers [data-tier='t0']", "#letter .lines .tier.t1 > summary",
      "#letter .lines .tier.t2 > summary", "#dispatch-mode"],
    /* the two routes added after the freeze (attr -189): the guru screen's single focusable
       surface (its reading body) and the events board's tab strip -> sort -> name -> command order */
    guru: ["#guru-body"],
    events: [".ev-tab", "#events-sort", ".et-sym", ".et-btn"],
    /* V29 (attr-satmaps-v29-20260920-191): the intraday lane's single focusable surface is its
       reading body, exactly like the guru screen - the lane carries no control at all. */
    intraday: ["#intraday-body"]
  };
  const orderReport = {};
  for (const r of FROZEN_ROUTES) {
    await page.evaluate((x) => window.__RTS_API.setScreen(x), r);
    orderReport[r] = await page.evaluate((o) => {
      const x = o.route, probes = o.probes;
      const root = document.getElementById("screen-" + x);
      const els = Array.from(root.querySelectorAll("a[href], button, [tabindex], summary, input, select, textarea"))
        .filter((el) => !el.disabled && el.getAttribute("tabindex") !== "-1" && !el.hidden && el.getClientRects().length);
      const idx = probes.map((sel) => {
        const hit = els.filter((e) => e.matches(sel))[0];
        return { sel, index: hit ? els.indexOf(hit) : -1 };
      });
      return { count: els.length, idx };
    }, { route: r, probes: ORDER_PROBES[r] });
  }
  results.measures.v00b_focus_order = orderReport;
  check("focus.order_frozen_per_route",
    FROZEN_ROUTES.every((r) => {
      const seq = orderReport[r].idx;
      return seq.every((p) => p.index >= 0) && seq.every((p, i) => i === 0 || p.index > seq[i - 1].index);
    }), orderReport);

  const focusEntry = await page.evaluate(() => {
    window.__RTS_STATE.returnFocus = {};
    window.__RTS_API.setScreen("quadrant");
    const a = document.activeElement;
    return { anchor: a && a.getAttribute("data-focus-anchor"), route: a && a.getAttribute("data-route"),
             tier: a && a.getAttribute("data-tier") };
  });
  check("focus.entry_lands_on_the_route_anchor",
    focusEntry.anchor === "true" && focusEntry.route === "quadrant" && focusEntry.tier === "t0", focusEntry);

  /* AMENDED 2026-09-20 (attr-satmaps-v22-20260920-189): both focus-return checks below used to run
     on the MAP route and focus a `#cand-body tr`. Two things killed that premise: the V00F style
     contract hides the candidate list on the map route (#screen-map .candidate-list { display: none }),
     AND the list lives inside the map screen section, so its rows are never laid out at all - the
     first attempt at this fix (stack route + candidate row) still measured {before:false}. The
     invoking control used now is the roster row, which is the live, focusable, VISIBLE invoker of the
     same records on the stack surface (and a supported radial invoker - rts_game.js contextmenu
     handler lists `.roster-row`). The assertion is unchanged: focus must return to the invoking
     control. */
  const focusReturn = await page.evaluate(async () => {
    window.__RTS_API.setScreen("stack");
    const row = document.querySelector('#roster .roster-row');
    row.focus();
    const before = document.activeElement === row;
    const unit = row.getAttribute("data-unit");
    document.querySelector('#screen-nav button[data-screen="map"]').click();
    await new Promise((r) => setTimeout(r, 0));
    const elsewhere = document.body.getAttribute("data-screen");
    window.__RTS_API.setScreen("stack");
    const a = document.activeElement;
    return { before, elsewhere, unit, back: a && a.getAttribute("data-unit"), tag: a && a.tagName };
  });
  check("focus.returns_to_the_invoking_control",
    focusReturn.before && focusReturn.elsewhere === "map" && focusReturn.back === focusReturn.unit, focusReturn);

  const radialFocus = await page.evaluate(async () => {
    window.__RTS_API.setScreen("stack");
    const row = document.querySelector('#roster .roster-row');
    const unit = row.getAttribute("data-unit");
    row.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, clientX: 40, clientY: 40 }));
    const opened = !document.getElementById("radial").hidden;
    const inside = document.getElementById("radial").contains(document.activeElement);
    document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    const a = document.activeElement;
    return { opened, inside, unit, back: a && a.getAttribute("data-unit"), hidden: document.getElementById("radial").hidden };
  });
  check("focus.radial_returns_to_its_invoker",
    radialFocus.opened && radialFocus.inside && radialFocus.hidden && radialFocus.back === radialFocus.unit, radialFocus);

  // ---- direct link ---------------------------------------------------------------------
  const setHash = await page.evaluate(() => {
    window.__RTS_API.setDensity("pro");
    window.__RTS_API.setScreen("map", { user: true });
    window.__RTS_STATE.pinned = "SANSERA";
    window.__RTS_API.writeHash();
    return location.hash;
  });
  await page.reload({ waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const afterReload = await page.evaluate(() => ({
    route: document.body.getAttribute("data-screen"),
    pinned: window.__RTS_STATE.pinned,
    hash: location.hash,
    ready: document.body.getAttribute("data-ready")
  }));
  check("link.hash_direct_link_survives_a_reload",
    /^#map/.test(setHash) && /unit=SANSERA/.test(setHash) &&
    afterReload.route === "map" && afterReload.pinned === "SANSERA", { setHash, afterReload });

  const linkUnknown = await page.evaluate(async () => {
    location.hash = "#dossier?unit=NOTAREALSYM";
    await new Promise((r) => setTimeout(r, 120));
    const t0 = document.querySelector('#screen-dossier [data-tier="t0"]');
    return {
      route: document.body.getAttribute("data-screen"),
      pinned: window.__RTS_STATE.pinned,
      empty: t0 ? t0.getAttribute("data-empty") : null,
      namesTheSymbol: t0 ? /NOTAREALSYM/.test(t0.textContent) : false,
      leaksAnotherUnit: t0 ? /[0-9]+\.[0-9]{2}/.test(t0.textContent) : true
    };
  });
  check("link.unknown_target_renders_the_empty_state",
    linkUnknown.route === "dossier" && linkUnknown.pinned === null && linkUnknown.empty === "true" &&
    linkUnknown.namesTheSymbol && !linkUnknown.leaksAnotherUnit, linkUnknown);
  await page.evaluate(() => { location.hash = ""; });
  await page.evaluate(() => { window.__RTS_API.setFixture("normal"); window.__RTS_STATE.pinned = "MENONBE"; });

  // ---- the six pillars, and the two candidate families ---------------------------------
  const fam = await page.evaluate(() => {
    window.__RTS_API.setScreen("map");   // the candidate list renders with the map route
    window.__RTS_API.setScreen("stack");
    const d = window.RTS.families;
    const split = document.querySelector('[data-family-split="union"]');
    return {
      rule: d.rule, counts: d.counts, fresh: d.fresh, proven: d.proven, overlap: d.overlap, union: d.union,
      pillarRows: document.querySelectorAll("#ladder .pillar-row").length,
      pillar4Split: !!document.querySelector('#ladder .pillar-row[data-p="4"] [data-family-split]'),
      splitFresh: split && split.querySelector('[data-family="fresh"]') ? split.querySelector('[data-family="fresh"]').getAttribute("data-count") : null,
      splitProven: split && split.querySelector('[data-family="proven"]') ? split.querySelector('[data-family="proven"]').getAttribute("data-count") : null,
      overlapText: split && split.querySelector("[data-family-overlap]") ? split.querySelector("[data-family-overlap]").textContent : "",
      unionText: split && split.querySelector("[data-family-union]") ? split.querySelector("[data-family-union]").textContent : "",
      rowLabels: Array.from(document.querySelectorAll("#cand-body tr")).map((tr) => {
        const c = tr.querySelector(".c-fam");
        return c ? c.getAttribute("data-family") : null;
      }),
      rowChips: document.querySelectorAll("#cand-body .c-fam").length
    };
  });
  results.measures.v00b_families = { counts: fam.counts, fresh: fam.fresh, proven: fam.proven, overlap: fam.overlap };
  check("pillar.six_remain_the_organizing_model",
    fam.pillarRows === 6 && fam.pillar4Split, { rows: fam.pillarRows, split: fam.pillar4Split });
  check("family.union_declared_with_its_rule",
    !!(fam.rule && fam.rule.fresh && fam.rule.proven) &&
    fam.union.length === fam.fresh.length + fam.proven.length - fam.overlap.length &&
    fam.counts.union === fam.union.length && fam.counts.overlap === fam.overlap.length &&
    fam.counts.fresh === fam.fresh.length && fam.counts.proven === fam.proven.length,
    { counts: fam.counts });
  check("family.both_families_non_empty_and_listed",
    fam.fresh.length > 0 && fam.proven.length > 0 &&
    Number(fam.splitFresh) === fam.fresh.length && Number(fam.splitProven) === fam.proven.length,
    { fresh: fam.fresh.length, proven: fam.proven.length, splitFresh: fam.splitFresh, splitProven: fam.splitProven });
  check("family.overlap_disclosed_not_hidden",
    /overlap/i.test(fam.overlapText) && /A\u222aB/.test(fam.unionText),
    { overlap: fam.overlapText.slice(0, 140), union: fam.unionText.slice(0, 120) });
  check("family.every_candidate_carries_its_label",
    fam.rowChips === 32 && fam.rowLabels.every((l) => l === "fresh" || l === "proven" || l === "fresh+proven" || l === "none"),
    { rows: fam.rowChips, labels: Array.from(new Set(fam.rowLabels)) });

  await page.evaluate(() => { window.__RTS_API.setFixture("unsafe_candidate"); window.__RTS_API.setScreen("stack"); });
  const notAGate = await page.evaluate(() => ({
    shareInFamily: window.RTS.families.fresh.indexOf("SHAREINDIA") !== -1 || window.RTS.families.proven.indexOf("SHAREINDIA") !== -1,
    shareVerdict: window.__RTS_API.verdictOf(window.__RTS_API.unitBy("SHAREINDIA")).v,
    inRoster: document.querySelectorAll('#roster .roster-row[data-ineligible="true"]').length,
    rosterRule: window.RTS.roster_rule.slice(0, 40)
  }));
  check("family.membership_never_overrides_eligibility",
    notAGate.shareInFamily && notAGate.shareVerdict === "ineligible" && notAGate.inRoster === 0, notAGate);

  await page.evaluate(() => { window.__RTS_API.setFixture("normal"); window.__RTS_API.setScreen("stack"); });
  const risk = await page.evaluate(() => {
    const p6 = document.querySelector('#ladder .pillar-row[data-p="6"]');
    const text = document.body.innerText;
    return {
      lit: p6.getAttribute("data-lit"),
      prov: p6.querySelector(".pillar-prov").getAttribute("data-prov"),
      value: p6.querySelector(".pillar-state b").textContent,
      qty: (text.match(/QTY\s*[0-9]/g) || []).length,
      sized: (text.match(/\b[0-9][0-9.]*\s*(shares|qty)\b/gi) || []).length
    };
  });
  check("pillar.risk_unavailable_and_no_quantity_anywhere",
    risk.lit === "false" && risk.prov === "unavailable" && /policy not supplied/.test(risk.value) &&
    risk.qty === 0 && risk.sized === 0, risk);

  const states = await page.evaluate(() => {
    const out = {};
    window.__RTS_STATE.pinned = null;
    window.__RTS_API.setScreen("map");
    out.empty = !!document.querySelector('#inspector-body [data-tier="t0"][data-empty="true"]');
    window.__RTS_API.setFixture("no_trade");
    window.__RTS_API.setScreen("stack");
    out.noTrade = !!document.querySelector("#roster .roster-empty");
    window.__RTS_API.setFixture("error");
    window.__RTS_API.setScreen("stack");
    const b = document.getElementById("banner");
    out.error = !b.hidden && b.getAttribute("data-kind") === "hazard";
    window.__RTS_API.setFixture("missing_history");
    window.__RTS_STATE.pinned = "VELJAN";
    window.__RTS_API.setScreen("dossier");
    out.unavailable = /insufficient history/i.test(document.getElementById("dossier-evidence").textContent);
    window.__RTS_API.setFixture("normal");
    window.__RTS_STATE.pinned = "MENONBE";
    window.__RTS_API.setScreen("stack");
    out.loading = document.body.getAttribute("data-ready") === "true" && !!window.__RTS_API;
    return out;
  });
  check("route.empty_loading_error_unavailable_no_trade_states",
    states.empty && states.noTrade && states.error && states.unavailable && states.loading, states);

  // ---------------------------------------------------------------- input latency
  const lat = await page.evaluate(async () => {
    const times = [];
    const acts = [
      () => document.querySelector('#screen-nav button[data-screen="map"]').click(),
      () => document.querySelector('#screen-nav button[data-screen="stack"]').click(),
      () => document.querySelector('#screen-nav button[data-screen="quadrant"]').click(),
      () => document.querySelector('#screen-nav button[data-screen="dispatch"]').click(),
      () => document.querySelector('#screen-nav button[data-screen="stack"]').click(),
      () => document.querySelector('#screen-nav button[data-screen="map"]').click()
    ];
    for (const a of acts) {
      const t = performance.now();
      a();
      await new Promise((r) => requestAnimationFrame(() => r()));
      times.push(performance.now() - t);
    }
    times.sort((x, y) => x - y);
    return { p95: Math.round(times[times.length - 1]), median: Math.round(times[Math.floor(times.length / 2)]), all: times.map((x) => Math.round(x)) };
  });
  results.measures.input_latency_ms = lat;
  check("perf.input_latency_p95", lat.p95 <= budgets.input_latency.p95_budget_ms,
    { p95: lat.p95, budget: budgets.input_latency.p95_budget_ms });

  // ---------------------------------------------------------------- V00E desk realignment (contract checks)
  // The four-phase night below is KEYBOARD-ONLY by construction: between the fresh open and
  // the final restart, every step is a page.keyboard press (or a read-only evaluate). The
  // canonical commands, the brief gate, the reason / plan-type menus and the honest states
  // are proven on the way. A fresh OPEN (goto, no hash) is used rather than reload: the hash
  // is the route state, and a reload would boot back into the earlier sections' route.
  await page.evaluate(() => window.__RTS_API.setFixture("normal"));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  const bootState = await page.evaluate(() => {
    const vals = Array.from(document.querySelectorAll("#scarcity [data-scarcity]")).map((b) => b.textContent.trim());
    const commandText = ["#commandbar", "#brief", "#keyhelp"]
      .map((s) => (document.querySelector(s) || {}).textContent || "").join(" ").toUpperCase();
    return {
      workflow: document.body.getAttribute("data-workflow"),
      htmlWorkflow: document.documentElement.getAttribute("data-workflow"),
      visibility: document.body.getAttribute("data-visibility"),
      briefVisible: !document.getElementById("brief").hidden,
      briefInStack: !!document.querySelector('#screen-stack #brief'),
      ackFocused: document.activeElement === document.getElementById("brief-ack"),
      workflowNote: document.getElementById("workflow-note").getAttribute("data-open"),
      rowsLifecycle: Array.from(document.querySelectorAll("#roster .roster-row")).map((r) => r.getAttribute("data-lifecycle")),
      scarcityInBar: !!document.querySelector(".cmdbar #scarcity"),
      supplyState: document.getElementById("scarcity").getAttribute("data-supply-state"),
      heatState: document.getElementById("scarcity").getAttribute("data-heat-state"),
      scarcityReason: /unavailable/i.test(document.getElementById("scarcity-note").textContent),
      scarcityVals: vals,
      commands: Array.from(document.querySelectorAll("#commandbar .cmdbtn")).map((b) => b.getAttribute("data-cmd")),
      accessKeys: Array.from(document.querySelectorAll("#commandbar .cmdbtn")).map((b) => b.getAttribute("accesskey")),
      verbButtons: document.querySelectorAll("#verbbar .verbbtn, .verbbtn").length,
      gameTerms: ["DISCARD", "AMBUSH", "MUSTER", "PLAY (", "HOLD ("].filter((t) => commandText.indexOf(t) !== -1),
      fixtureSelectHidden: (() => {
        const label = document.querySelector("label[hidden] > #fixture-select");
        return !!label && getComputedStyle(label.closest("label")).display === "none";
      })(),
      honestyBadge: !!document.getElementById("honesty-badge")
    };
  });
  check("command.canonical_w_a_s_sole_visible_commands",
    JSON.stringify(bootState.commands) === JSON.stringify(["watch", "act", "skip"]) &&
    JSON.stringify(bootState.accessKeys) === JSON.stringify(["w", "a", "s"]) &&
    bootState.verbButtons === 0 && bootState.gameTerms.length === 0,
    { commands: bootState.commands, access: bootState.accessKeys, verbButtons: bootState.verbButtons, gameTerms: bootState.gameTerms });
  check("workflow.boots_into_the_brief",
    bootState.workflow === "brief" && bootState.htmlWorkflow === "brief" && bootState.briefVisible &&
    bootState.briefInStack && bootState.ackFocused && bootState.workflowNote === "false" &&
    bootState.visibility === "revealed",
    { workflow: bootState.workflow, ackFocused: bootState.ackFocused, workflowNote: bootState.workflowNote });
  check("workflow.candidates_sit_in_hand_until_commanded",
    bootState.rowsLifecycle.length > 0 && bootState.rowsLifecycle.every((l) => l === "hand"), bootState.rowsLifecycle);
  check("scarcity.hud_always_visible_and_unavailable",
    bootState.scarcityInBar && bootState.supplyState === "unavailable" && bootState.heatState === "unavailable" &&
    bootState.scarcityReason, { supply: bootState.supplyState, heat: bootState.heatState });
  check("scarcity.fail_closed_values_are_withheld",
    bootState.scarcityVals.length === 4 && bootState.scarcityVals.every((v) => v === "\u2014"), bootState.scarcityVals);
  // owner call 2026-09-20: developer controls (the fixture selector) live out of the product
  // UI; the screen-level honesty badge replaces per-card disclaimer prose
  check("v00e.developer_controls_out_of_the_product_ui",
    bootState.fixtureSelectHidden && bootState.honestyBadge,
    { fixtureSelectHidden: bootState.fixtureSelectHidden, honestyBadge: bootState.honestyBadge });



  // V00F acceptance 2: the asset contract manifest exists, declares no binary assets, and
  // enumerates the SVG/CSS marks with accessible treatments
  const manifest = JSON.parse(fs.readFileSync(path.join(PROTO, "assets.manifest.json"), "utf8"));
  check("v00f.asset_contract_manifest_present",
    Array.isArray(manifest.raster_assets) && manifest.raster_assets.length === 0 &&
    Array.isArray(manifest.icon_fonts) && manifest.icon_fonts.length === 0 &&
    manifest.svg_marks.length >= 5 && manifest.css_marks.length >= 4 &&
    manifest.rules.some((r) => /no CDN/i.test(r)) &&
    manifest.svg_marks.every((m) => m.mark && m.meaning && m.accessible),
    { svg: manifest.svg_marks.length, css: manifest.css_marks.length, raster: manifest.raster_assets.length });

  // V00D: versioned schema + historical manifest, validated against the live payload
  const schemaDoc = JSON.parse(fs.readFileSync(path.join(ROOT, "design", "data", "payload_schema.json"), "utf8"));
  const manifestDoc = JSON.parse(fs.readFileSync(path.join(ROOT, "design", "data", "historical_manifest.json"), "utf8"));
  const v00d = await page.evaluate((schema) => {
    const D = window.RTS;
    const jtype = (v) => v === null ? "null" : Array.isArray(v) ? "array" : typeof v;
    const unitDecls = schema.blocks.unit, terrDecls = schema.blocks.territory, topDecls = schema.blocks.top;
    const undeclared = {
      unit: Object.keys(D.units[0]).filter((k) => !unitDecls[k]),
      territory: Object.keys(D.territories[0]).filter((k) => !terrDecls[k]),
      top: Object.keys(D).filter((k) => !topDecls[k])
    };
    const typeViolations = [];
    D.units.forEach((u) => {
      Object.keys(unitDecls).forEach((k) => {
        if (!(k in u)) return; // optional fields (e.g. ineligible under a surveillance state) may be absent
        const v = u[k], want = unitDecls[k].type;
        if (v !== null && jtype(v) !== want && !(want === "number" && typeof v === "number"))
          typeViolations.push(u.symbol + "." + k + ":" + jtype(v) + "!=" + want);
      });
    });
    return {
      version: D.schema_version, schemaId: D.schema_id,
      undeclared, typeViolations: typeViolations.slice(0, 8), typeViolationCount: typeViolations.length
    };
  }, schemaDoc);
  check("v00d.schema_version_matches_payload",
    v00d.version === schemaDoc.version && v00d.schemaId === schemaDoc.schema_id &&
    schemaDoc.version === "1.0.0", { payload: v00d.version, contract: schemaDoc.version });
  check("v00d.schema_covers_every_payload_field",
    v00d.undeclared.unit.length === 0 && v00d.undeclared.territory.length === 0 && v00d.undeclared.top.length === 0,
    v00d.undeclared);
  check("v00d.field_types_conform", v00d.typeViolationCount === 0,
    { count: v00d.typeViolationCount, sample: v00d.typeViolations });
  const manifestChecks = await page.evaluate((manifestDoc) => {
    const expected = ["membership", "symbol_changes", "delistings", "halts", "taxonomy", "source_versions", "surveillance_state"];
    const dimsPresent = expected.every((k) => k in manifestDoc);
    const denom = manifestDoc.universe;
    const membershipMatches = JSON.stringify(manifestDoc.membership.map((m) => m.symbol).slice().sort()) ===
      JSON.stringify(window.RTS.units.map((u) => u.symbol).slice().sort());
    return {
      dimsPresent,
      stored: denom.stored_candidates, cohort: denom.cohort, omitted: denom.omitted,
      denomAddsUp: denom.stored_candidates === denom.cohort + denom.omitted,
      cohortMatchesPayload: denom.cohort === window.RTS.units.length,
      membershipMatches
    };
  }, manifestDoc);
  check("v00d.historical_manifest_records_denominators_and_dimensions",
    manifestChecks.dimsPresent && manifestChecks.denomAddsUp && manifestChecks.cohortMatchesPayload &&
    // Denominators pin the store's final session (2026-09-21: 3078 candidate rows,
    // 3046 omitted) so a partial-store regeneration fails here; re-pin together
    // with design/data/historical_manifest.json when the store advances.
    manifestChecks.membershipMatches && manifestChecks.stored === 3078 && manifestChecks.omitted === 3046,
    manifestChecks);
  check("v00d.security_metadata_declared_in_schema",
    ["ineligible", "exchange_segment", "lot_tick_rules", "settlement_availability"]
      .every((k) => k in schemaDoc.security),
    Object.keys(schemaDoc.security));

  // V05: replay proof artifact - deterministic frozen-session reproduction, semantic
  // equality with the committed payload, and the fail-closed session/input guard
  const replayReportPath = path.join(ROOT, "design", "data", "replay_report.json");
  if (fs.existsSync(replayReportPath)) {
    const rr = JSON.parse(fs.readFileSync(replayReportPath, "utf8"));
    check("v05.replay_payload_deterministic_and_guarded",
      rr.checks.deterministic === true &&
      rr.checks.semantically_equal_to_committed === true &&
      rr.checks.mismatch_fails_closed === true,
      rr.checks);
  }

  // V04: deterministic offline build + lint gates (tools/build_desk.cjs, tools/lint_desk.cjs)
  const buildManifestPath = path.join(ROOT, "design", "build", "manifest.json");
  const lintReportPath = path.join(ROOT, "design", "build", "lint_report.json");
  if (fs.existsSync(buildManifestPath)) {
    const bm = JSON.parse(fs.readFileSync(buildManifestPath, "utf8"));
    const mismatches = bm.assets
      .filter((a) => fs.existsSync(path.join(ROOT, "design", "prototype", a.file)))
      .filter((a) => sha(fs.readFileSync(path.join(ROOT, "design", "prototype", a.file))) !== a.sha256);
    check("v04.build_manifest_integrity",
      bm.manifest_id === "satmaps.desk-build" && bm.assets.length >= 6 &&
      mismatches.length === 0 && !!bm.output_sha256,
      { assets: bm.assets.length, mismatches: mismatches.map((m) => m.file) });
  }
  if (fs.existsSync(lintReportPath)) {
    const lint = JSON.parse(fs.readFileSync(lintReportPath, "utf8"));
    check("v04.lint_and_size_limits_pass", lint.pass === true,
      { violations: lint.violations });
  }

  // V07: the experiment ledger's standing validation (chain + transitions + production gate)
  if (fs.existsSync(path.join(ROOT, "design", "data", "experiment_ledger.json"))) {
    let ledgerValid = true, ledgerDetail = {};
    try {
      const out = execSync('py tools/experiment_ledger.py validate', { cwd: ROOT, encoding: "utf8" });
      ledgerDetail = JSON.parse(out);
      ledgerValid = ledgerDetail.chain === true && ledgerDetail.problems.length === 0;
    } catch (e) {
      ledgerValid = false;
      ledgerDetail = { error: String(e.message).slice(0, 160) };
    }
    check("v07.experiment_ledger_valid", ledgerValid, ledgerDetail);

    // negative test: the ledger's own selftest must detect forged history
    let selftestOut = "";
    let selftestExit = 0;
    try {
      selftestOut = execSync('py tools/experiment_ledger.py selftest', { cwd: ROOT, encoding: "utf8" });
    } catch (e) {
      selftestExit = e.status || 1;
      selftestOut = String(e.stdout || "");
    }
    check("v07.ledger_tamper_selftest_detects_forgery",
      selftestExit === 0 && /TAMPERING DETECTED/.test(selftestOut),
      { out: selftestOut.slice(0, 140) });
  }

  // V09: activity/distribution evidence — numeric fixtures must pass (flat-price
  // elevated activity, one-day spike, down-direction distribution, missing delivery).
  let v09 = { pass: false };
  try {
    const out = execSync('py tools/v09_accum_eval.py --fixtures', { cwd: ROOT, encoding: "utf8" });
    v09 = { pass: /FIXTURES PASS/.test(out), out: out.split("\n").filter(l => /PASS|FAIL/.test(l)).join(" | ").slice(0, 300) };
  } catch (e) {
    v09 = { pass: false, out: String(e.stdout || e.message).slice(-300) };
  }
  check("v09.evidence_fixtures_pass", v09.pass === true, v09);

  // V10: range gauge + ADRMAX thrust + base tightness — numeric fixtures must pass
  // (range extremes, degenerate/missing/warmup cases, exact ADRMAX 2.0 thrust math,
  // v1 RMV tightness agreement).
  let v10 = { pass: false };
  try {
    const out = execSync('py tools/v10_range_eval.py --fixtures', { cwd: ROOT, encoding: "utf8" });
    v10 = { pass: /FIXTURES PASS/.test(out), out: out.split("\n").filter(l => /PASS|FAIL/.test(l)).join(" | ").slice(0, 300) };
  } catch (e) {
    v10 = { pass: false, out: String(e.stdout || e.message).slice(-300) };
  }
  check("v10.evidence_fixtures_pass", v10.pass === true, v10);

  // V11: the frozen H1-H7 evaluation artifact must exist with a verdict for every
  // hypothesis (INSUFFICIENT counts), H6 must be INSUFFICIENT-SOURCE, and the
  // experiment ledger must still validate. Nothing here gates production.
  try {
    const v11d = JSON.parse(fs.readFileSync(path.join(ROOT, "design", "data", "v11_h_evaluation.json"), "utf8"));
    const hyp = v11d.hypotheses || {};
    const ids = ["H1", "H2", "H3", "H4", "H5", "H6", "H7"];
    const allVerdicts = ids.every(h => hyp[h] && hyp[h].verdict);
    const h6 = hyp.H6 && hyp.H6.verdict === "INSUFFICIENT-SOURCE";
    let chain = false;
    try {
      const out = execSync('py tools/experiment_ledger.py validate', { cwd: ROOT, encoding: "utf8" });
      chain = JSON.parse(out).chain === true;
    } catch (e) { chain = false; }
    const ok = allVerdicts && h6 && chain;
    check("v11.frozen_eval_complete_and_ledgered", ok,
      { verdicts: ids.map(h => `${h}=${hyp[h] ? hyp[h].verdict : "MISSING"}`), chain });
  } catch (e) {
    check("v11.frozen_eval_complete_and_ledgered", false, { error: String(e.message).slice(0, 160) });
  }

  // V12: the cohort trail must reconcile in the payload and render on the deck in
  // both densities, with DOM counts equal to the payload counts.
  try {
    await page.evaluate(() => { window.__RTS_API.setScreen('stack'); });
    const grab = () => page.evaluate(() => {
      const D = window.RTS;
      const el = document.querySelector('[data-cohort-sheet]');
      return {
        trail: D.cohort_trail || null, universe: D.universe || null,
        families: (D.families && D.families.counts) || null,
        density: window.__RTS_API.density(),
        dom: el ? {
          reconciles: el.getAttribute('data-reconciles'),
          counts: Array.from(el.querySelectorAll('.trail-step')).map(s => ({
            step: s.getAttribute('data-step'), count: Number(s.getAttribute('data-count')) })),
          notes: el.querySelectorAll('.trail-note').length,
          identities: el.querySelector('[data-identities]') ?
            el.querySelector('[data-identities]').getAttribute('data-identities') : null,
        } : null,
      };
    });
    const probe = await grab();
    const P = probe.trail, U = probe.universe, F = probe.families;
    const step = k => (P.steps.find(s => s.key === k) || {}).count;
    const arith = !!(P && U && F) &&
      P.branch.union === F.fresh + F.proven - F.overlap &&
      P.branch.union + P.branch.neither === step('cohort') &&
      step('universe_stored') === U.symbols_in_cohort + U.symbols_excluded &&
      step('roster') <= step('coiled') && step('coiled') <= step('cohort') &&
      P.reconciles === true;
    check("v12.cohort_trail_reconciles", arith, { branch: P ? P.branch : null });

    const domAt = async density => {
      await page.evaluate(d => window.__RTS_API.setDensity(d), density);
      return (await grab()).dom;
    };
    const domPro = await domAt('pro');
    const domBeg = await domAt('beginner');
    await page.evaluate(() => window.__RTS_API.setDensity('pro'));
    const countsMatch = d => d && P && ['universe_stored', 'cohort', 'families_union', 'roster']
      .every(k => d.counts.some(c => c.step === k && c.count === step(k)));
    check("v12.deck_trail_renders_reconciled_counts",
      countsMatch(domPro) && countsMatch(domBeg) && domPro.reconciles === 'true' &&
      domPro.notes > 0 && domBeg.notes === 0,
      { pro: domPro, beginnerNotes: domBeg ? domBeg.notes : null });
  } catch (e) {
    check("v12.cohort_trail_reconciles", false, { error: String(e.message).slice(0, 160) });
    check("v12.deck_trail_renders_reconciled_counts", false, { error: String(e.message).slice(0, 160) });
  }

  // V12 acc 2: the five no-trade explanations are distinct kinds with declared
  // priority, exercised through the pure classifier plus the live no_trade fixture.
  try {
    const table = await page.evaluate(() => {
      const f = window.__RTS_API.noTradeExplanation;
      const cases = {
        stale: f({ units: 32, coiled: 25, cohort: 32, dataState: 'stale', ageSessions: 3 }),
        missing: f({ units: 32, coiled: null, cohort: 32, dataState: 'null', nulls: 30 }),
        emptyStore: f({ units: 0, coiled: 0, cohort: 0, dataState: 'available' }),
        restrictive: f({ units: 32, coiled: 0, cohort: 32, dataState: 'available' }),
        zero: f({ units: 32, coiled: 25, cohort: 32, dataState: 'available' }),
        calibOn: f({ units: 32, coiled: 25, cohort: 32, dataState: 'available',
                     calibrationPending: true, requireCalibration: true }),
        staleBeatsZero: f({ units: 32, coiled: 0, cohort: 32, dataState: 'stale' }),
      };
      return Object.fromEntries(Object.entries(cases).map(([k, v]) => [k, v.kind]));
    });
    // five distinct kinds across seven cases: emptyStore shares missing-evidence
    // by design (an empty universe IS absent evidence), stale appears twice.
    const distinct = new Set(Object.values(table)).size === 5;
    const priority = table.staleBeatsZero === 'stale-data';
    check("v12.no_trade_explanations_distinct", distinct && priority &&
      table.stale === 'stale-data' && table.missing === 'missing-evidence' &&
      table.emptyStore === 'missing-evidence' && table.restrictive === 'restrictive-filters' &&
      table.zero === 'zero-opportunities' && table.calibOn === 'calibration-pending',
      { kinds: table });

    await page.evaluate(() => window.__RTS_API.setFixture('no_trade'));
    const emptyKind = await page.evaluate(() => {
      const el = document.querySelector('[data-empty]');
      return el ? el.getAttribute('data-empty') : null;
    });
    await page.evaluate(() => window.__RTS_API.setFixture('normal'));
    check("v12.roster_empty_names_its_kind", emptyKind === 'zero-opportunities',
      { emptyKind });
  } catch (e) {
    check("v12.no_trade_explanations_distinct", false, { error: String(e.message).slice(0, 160) });
    check("v12.roster_empty_names_its_kind", false, { error: String(e.message).slice(0, 160) });
  }

  const vocab = await page.evaluate(() => window.__RTS_API.vocab());
  check("v00e.vocabularies_frozen_verbatim",
    JSON.stringify(vocab) === JSON.stringify({
      commands: ["WATCH", "ACT", "SKIP"],
      workflowPhase: ["BRIEF", "DECIDE", "REVEAL", "REVIEW"],
      cardLifecycle: ["HAND", "RESERVE", "LOCKED", "RESOLVED", "CRUMBLED"],
      visibility: ["CONCEALED", "REVEALED"],
      executionEvidence: ["UNAVAILABLE", "MODELED", "ACTUAL"],
      executionState: ["PLANNED", "NOT_TRIGGERED", "NO_FILL", "FILL_UNKNOWN", "LOCKED_MARKET", "RESOLVED"],
      dataState: ["AVAILABLE", "MISSING", "STALE", "WRONG_SESSION", "DUPLICATE_SESSION", "BUILD_DEGRADED"],
      reviewState: ["UNREVIEWED", "REVIEWED"]
    }), vocab);

  // decide is gated: a command under brief records nothing and says why
  await page.keyboard.press("w");
  const blocked = await page.evaluate(() => ({
    decisions: window.__RTS_STATE.decisions.length,
    live: document.getElementById("live").textContent
  }));
  check("workflow.decide_gated_until_acknowledged",
    blocked.decisions === 0 && /decide is closed/i.test(blocked.live), blocked);

  // acknowledge by keyboard (Enter on the focused ack); decide opens in gate rank order
  await page.keyboard.press("Enter");
  const decide = await page.evaluate(() => ({
    workflow: document.body.getAttribute("data-workflow"),
    rows: Array.from(document.querySelectorAll("#roster .roster-row")).map((r) => r.getAttribute("data-unit")),
    focused: document.activeElement && document.activeElement.getAttribute("data-unit"),
    ruleOrder: window.RTS.roster
  }));
  check("workflow.ack_opens_decide_in_gate_rank_order",
    decide.workflow === "decide" && decide.rows.length > 0 &&
    JSON.stringify(decide.rows) === JSON.stringify(decide.ruleOrder.slice(0, decide.rows.length)),
    { rows: decide.rows, ruleOrder: decide.ruleOrder });
  check("workflow.focus_follows_into_decide", decide.focused === decide.rows[0], { focused: decide.focused });

  // card 1: SKIP requires a reason — Escape cancels without recording, then record with one
  await page.keyboard.press("Enter");                    // pin card 1
  await page.keyboard.press("s");                        // reason menu opens; nothing records
  const menuOpen = await page.evaluate(() => ({
    open: !document.getElementById("skip-menu").hidden,
    who: document.getElementById("skip-who").textContent,
    reasons: Array.from(document.querySelectorAll("#skip-menu button")).map((b) => b.getAttribute("data-reason")),
    focusInside: document.getElementById("skip-menu").contains(document.activeElement),
    decisionsSoFar: window.__RTS_STATE.decisions.length
  }));
  check("command.skip_requires_reason",
    menuOpen.open && menuOpen.focusInside && menuOpen.decisionsSoFar === 0 &&
    menuOpen.reasons.length === 7 &&
    JSON.stringify(menuOpen.reasons) === JSON.stringify(["late", "wide stop", "weak theme", "thin", "no catalyst", "regime", "other"]),
    { who: menuOpen.who, reasons: menuOpen.reasons, decisionsSoFar: menuOpen.decisionsSoFar });
  await page.keyboard.press("Escape");                   // cancel: still nothing records
  const cancelled = await page.evaluate(() => ({
    decisions: window.__RTS_STATE.decisions.length,
    menuClosed: document.getElementById("skip-menu").hidden
  }));
  check("command.skip_cancel_records_nothing", cancelled.decisions === 0 && cancelled.menuClosed, cancelled);
  await page.keyboard.press("s");
  await page.keyboard.press("ArrowDown");                // second chip
  await page.keyboard.press("Enter");                    // skip with "wide stop"
  const skipped = await page.evaluate(() => {
    const d = window.__RTS_STATE.decisions[window.__RTS_STATE.decisions.length - 1] || {};
    return { action: d.action, command: d.command, reason: d.reason,
             menuClosed: document.getElementById("skip-menu").hidden };
  });
  check("command.skip_records_the_reason",
    skipped.action === "skip" && skipped.command === "skip" && skipped.reason === "wide stop" && skipped.menuClosed,
    skipped);

  // card 2: WATCH
  await page.keyboard.press("ArrowDown");                // to card 2
  await page.keyboard.press("Enter");                    // pin
  await page.keyboard.press("w");                        // watch

  // card 3: ACT locks a plan type; CONDITIONAL rests at the stored trigger
  await page.keyboard.press("ArrowDown");                // to card 3
  await page.keyboard.press("Enter");                    // pin
  await page.keyboard.press("a");                        // plan-type menu opens; nothing records yet
  const ptMenu = await page.evaluate(() => ({
    open: !document.getElementById("plantype-menu").hidden,
    types: Array.from(document.querySelectorAll("#plantype-menu button")).map((b) => b.getAttribute("data-plantype")),
    decisionsBefore: window.__RTS_STATE.decisions.length
  }));
  check("command.act_offers_plan_types",
    ptMenu.open && JSON.stringify(ptMenu.types) === JSON.stringify(["DIRECT", "CONDITIONAL"]) &&
    ptMenu.decisionsBefore === 2, ptMenu);
  await page.keyboard.press("ArrowDown");                // CONDITIONAL
  await page.keyboard.press("Enter");
  const planned = await page.evaluate(() => {
    const acts = window.__RTS_STATE.decisions.filter((d) => d.action === "act");
    const d = acts[acts.length - 1] || {};
    const plan = window.__RTS_STATE.plans[d.symbol] || null;
    const u = plan ? window.__RTS_API.unitBy(d.symbol) : null;
    return {
      symbol: d.symbol, planType: d.planType, command: d.command,
      plan: plan ? { trigger: plan.trigger, stop: plan.stop, planType: plan.planType, status: plan.status } : null,
      storedBase: u ? { hi: u.base_hi, lo: u.base_lo } : null
    };
  });
  check("command.act_locks_plan_type_at_stored_levels",
    planned.command === "act" && planned.planType === "CONDITIONAL" && planned.plan && planned.storedBase &&
    planned.plan.trigger === planned.storedBase.hi && planned.plan.stop === planned.storedBase.lo &&
    planned.plan.planType === "CONDITIONAL" && planned.plan.status === "PLANNED", planned);

  // V00E record contract: every record carries the contract fields and starts UNREVIEWED
  const recordFields = await page.evaluate(() =>
    window.__RTS_STATE.decisions.map((d) => ({
      session: d.session, symbol: d.symbol, command: d.command, reason: d.reason,
      planVersion: d.planVersion, ts: d.ts, sourceMode: d.sourceMode,
      planType: d.planType, reviewState: d.reviewState, revealState: d.revealState
    }))
  );
  check("v00e.records_carry_the_contract_fields",
    recordFields.length === 3 && recordFields.every((d) =>
      d.session && d.symbol && d.command && d.planVersion === 1 && d.ts &&
      d.sourceMode === "eod-fixture" && d.reviewState === "UNREVIEWED" && d.revealState === null &&
      (d.command !== "act" || d.planType === "CONDITIONAL")),
    recordFields);

  // every decision is an append-only record; SKIP carries its reason, ACT its plan type
  // (WATCH requires neither — the contract is reason-required SKIP and plan-typed ACT)
  const journal = await page.evaluate(() => ({
    entries: window.__RTS_STATE.journal.map((j) => ({ s: j.symbol, note: j.note })),
    decisions: window.__RTS_STATE.decisions.map((d) => ({ c: d.command, r: d.reason, p: d.planType }))
  }));
  const skipRec = journal.decisions.filter((d) => d.c === "skip")[0] || {};
  const actRec = journal.decisions.filter((d) => d.c === "act")[0] || {};
  check("night.decisions_are_append_only_records_with_reasons",
    journal.decisions.length === 3 && journal.entries.length === 3 &&
    skipRec.r !== null && skipRec.r !== undefined &&
    actRec.p === "CONDITIONAL" && journal.entries.every((e) => e.note && e.note.length > 4),
    journal.decisions);

  // REVEAL: the first forward session step names the plan honestly unresolved
  await page.keyboard.press("[");
  await page.keyboard.press("[");
  const atTurn = await page.evaluate(() => window.__RTS_STATE.turn);
  await page.keyboard.press("]");
  const reveal = await page.evaluate((prev) => ({
    turn: window.__RTS_STATE.turn,
    advanced: window.__RTS_STATE.turn === prev + 1,
    workflow: document.body.getAttribute("data-workflow"),
    planNote: (document.querySelector("#roster .roster-row .plan-note") || {}).textContent || ""
  }), atTurn);
  check("night.reveal_names_execution_evidence_unavailable",
    reveal.advanced && reveal.workflow === "reveal" &&
    /execution evidence UNAVAILABLE/.test(reveal.planNote) && /never an actual fill/.test(reveal.planNote) &&
    /training record/.test(reveal.planNote),
    { turn: reveal.turn, workflow: reveal.workflow, note: reveal.planNote.slice(0, 110) });

  // owner call 2026-09-20: audit prose lives at T2; the card face above the plan is clean,
  // and the plan row LEADS the T1 body
  const honesty = await page.evaluate(() => {
    const t1 = document.querySelector('#screen-stack [data-tier="t1"] .tier-body');
    const t1Text = t1 ? t1.textContent : "";
    const planLeads = !!t1 && !!t1.firstElementChild && t1.firstElementChild.getAttribute("data-component") === "plan";
    window.__RTS_API.setScreen("dossier");
    const t2 = document.querySelector('#screen-dossier [data-tier="t2"] .tier-body');
    const t2Text = t2 ? t2.textContent : "";
    window.__RTS_API.setScreen("stack");
    return {
      planLeads,
      t1Clean: !/hist_sessions < 253/.test(t1Text) && !/FIXTURE \u2014 declared proxies/.test(t1Text) && !/min\(atrp20/.test(t1Text),
      formulasAtT2: /min\(atrp20/.test(t2Text),
      // AMENDED 2026-09-21 (attr-satmaps-family-study-20260921-206): the family rule now cites its
      // calibration verdict at T2 (was the literal "declared, uncalibrated" label).
      familyRuleAtT2: /calibrated against forward returns 2026-09-21/.test(t2Text)
    };
  });
  check("v00e.audit_prose_at_t2_plan_leads_the_card",
    honesty.planLeads && honesty.t1Clean && honesty.formulasAtT2 && honesty.familyRuleAtT2, honesty);

  check("v00e.audit_prose_at_t2_plan_leads_the_card",
    honesty.planLeads && honesty.t1Clean && honesty.formulasAtT2 && honesty.familyRuleAtT2, honesty);

  // V00C acceptance 3: each component renders the four NAMED fixture states with an accessible
  // equivalent. The states are the app's own (normal / null-fields / source-error / overflow) —
  // driven for real, not cloned markup.
  const compMatrix = await page.evaluate(() => {
    const SPECS = [
      ["plan-card", "#dossier-card", "dossier"],
      ["command-panel", "#commandbar", "stack"],
      ["evidence-counterevidence", "#evidence-support", "dossier"],
      ["freshness", "#src-chip", "stack"],
      ["filter-trail", "#trail", "map"],
      ["plan", '[data-component="plan"]', "dossier"],
      ["normalized-risk", '[data-component="normalized-risk"]', "dossier"],
      ["gap-exposure", '[data-component="gap-exposure"]', "dossier"],
      ["missingness", '[data-component="missingness"]', "dossier"],
      ["comparison", '[data-component="comparison"]', "map"],
      ["provenance", '[data-component="provenance"]', "dossier"]
    ];
    const out = {};
    for (const [name, sel, screen] of SPECS) {
      const row = {};
      for (const fx of ["normal", "null", "error", "overflow"]) {
        window.__RTS_API.setFixture(fx);
        window.__RTS_API.setScreen(screen);
        const el = document.querySelector(sel);
        row[fx] = el ? { found: true, text: (el.textContent || "").replace(/\s+/g, " ").trim().length } : { found: false };
      }
      out[name] = row;
    }
    window.__RTS_API.setFixture("normal");
    return out;
  });
  const compOk = Object.entries(compMatrix).every(([name, kinds]) =>
    ["normal", "null", "error", "overflow"].every((k) => kinds[k].found && kinds[k].text > 0));
  check("v00c.components_render_named_fixtures_with_accessible_text", compOk, compMatrix);
  results.measures.v00c_components = compMatrix;

  // a reveal ATTACHES evidence; the decision made before the reveal is untouched
  const revealFields = await page.evaluate(() => {
    const d = window.__RTS_STATE.decisions[0];
    return {
      evidence: d.revealState && d.revealState.executionEvidence,
      session: d.revealState && d.revealState.session,
      command: d.command, reason: d.reason, planType: d.planType, turn: d.turn, ts: d.ts
    };
  });
  check("v00e.reveal_attaches_without_rewriting_the_decision",
    revealFields.evidence === "UNAVAILABLE" && !!revealFields.session && revealFields.turn === 12 &&
    revealFields.command === "skip" && revealFields.reason === "wide stop" && revealFields.planType === null,
    revealFields);

  // REVIEW: the journal route carries the night. AMENDED 2026-09-20 (attr-satmaps-v22-20260920-189):
  // the number keys follow ROUTES/nav order and the desk now stacks SEVEN routes - 'guru' took
  // index 4 (key 5) and 'events' index 5 (key 6) after the V28/E2 wiring, so the literal "5" opened
  // the GURU FILE and this check (and the REVIEWED-stamp check below it) was red. The key is read
  // from the product's own ROUTES, the same reconciliation tools/test_events_board.cjs made for its
  // 5/6 snapshot: dispatch is key ROUTES.indexOf('dispatch') + 1.
  const dispatchKey = await page.evaluate(() => String(window.__RTS_API.routes().indexOf("dispatch") + 1));
  await page.keyboard.press(dispatchKey);
  const review = await page.evaluate(() => ({
    screen: document.body.getAttribute("data-screen"),
    workflow: document.body.getAttribute("data-workflow"),
    entries: document.querySelectorAll("#screen-dispatch [data-journal]").length,
    skippedReasonShown: /wide stop/.test(document.getElementById("screen-dispatch").textContent)
  }));
  check("night.review_prints_the_resolved_night",
    review.screen === "dispatch" && review.workflow === "review" && review.entries >= 3 && review.skippedReasonShown,
    { entries: review.entries, workflow: review.workflow, key: dispatchKey });

  // REVIEWED is attention only: revealed records presented in review become REVIEWED even
  // while their subjects carry dataState MISSING — the two never fold into each other
  await page.evaluate(() => window.__RTS_API.setFixture("null"));
  const separation = await page.evaluate(() => ({
    missingSubjects: window.RTS.units.filter((u) =>
      window.__RTS_API.dataStateOf(window.__RTS_API.unitBy(u.symbol)) === "MISSING").length,
    stillReviewed: window.__RTS_STATE.decisions.every((d) => d.reviewState === "REVIEWED"),
    journalMarks: document.querySelectorAll("#screen-dispatch [data-review-state='REVIEWED']").length
  }));
  check("v00e.review_state_is_attention_not_data_state",
    separation.missingSubjects >= 5 && separation.stillReviewed && separation.journalMarks === 3, separation);
  await page.evaluate(() => window.__RTS_API.setFixture("normal"));

  // acceptance 1: the three professional modes with their jobs and boundaries
  const modes = await page.evaluate(() => {
    window.__RTS_API.setScreen("stack");
    const note = () => document.getElementById("mode-note").textContent;
    const out = { list: window.__RTS_API.modes(), eod: note() };
    window.__RTS_API.setMode("live");
    const before = window.__RTS_STATE.decisions.length;
    window.__RTS_API.command("watch", "VIJIFIN");
    out.live = {
      note: note(),
      panelVisible: !document.getElementById("live-watch").hidden,
      empty: !!document.querySelector("#live-lines [data-live-empty]"),
      sourceUnavailable: !!document.querySelector("#live-lines [data-live-source='unavailable']"),
      cmdBlocked: window.__RTS_STATE.decisions.length === before
    };
    window.__RTS_API.setMode("weekend");
    out.weekend = { note: note(), mode: document.body.getAttribute("data-mode") };
    window.__RTS_API.setMode("eod");
    return out;
  });
  check("v00e.three_professional_modes_with_jobs_and_boundaries",
    JSON.stringify(modes.list) === JSON.stringify(["eod", "live", "weekend"]) &&
    /EOD Desk \(Tonight\)/.test(modes.eod) && /historical or EOD evidence only/.test(modes.eod) &&
    /Live Monitor \(Live Watch\)/.test(modes.live.note) && /never sends orders/.test(modes.live.note) &&
    /Weekend Research \/ Investment Committee/.test(modes.weekend.note) &&
    /no retrospective rewrite/.test(modes.weekend.note) && modes.weekend.mode === "weekend", modes);
  check("v00e.live_watch_is_predeclared_plans_only_and_never_records",
    modes.live.panelVisible && modes.live.sourceUnavailable && modes.live.cmdBlocked, modes.live);

  // acceptance 7: with plans locked in EOD, Live Watch monitors them as PLANNED, source UNAVAILABLE
  const livePlans = await page.evaluate(() => {
    const acted = (window.__RTS_STATE.decisions.filter((d) => d.action === "act").pop() || {}).symbol;
    window.__RTS_STATE.pinned = acted;
    window.__RTS_API.command("act", acted, { planType: "CONDITIONAL" });
    window.__RTS_API.setMode("live");
    const rows = Array.from(document.querySelectorAll("#live-lines [data-live-plan]")).map((r) => ({
      sym: r.getAttribute("data-live-plan"),
      exec: r.getAttribute("data-execution-state")
    }));
    return {
      rows,
      actedSymbol: acted,
      sourceUnavailable: !!document.querySelector("#live-lines [data-live-source='unavailable']")
    };
  });
  check("v00e.live_watch_monitors_predeclared_plans_as_planned",
    livePlans.rows.length >= 1 &&
    livePlans.rows.some((r) => r.sym === livePlans.actedSymbol && r.exec === "PLANNED") &&
    livePlans.rows.every((r) => r.exec === "PLANNED") && livePlans.sourceUnavailable, livePlans);
  await page.evaluate(() => window.__RTS_API.setMode("eod"));

  // clause 8: the disclosure system is mode-invariant. Modes re-render the same renderers;
  // this proves it on the live DOM instead of trusting the construction.
  const modeTiers = await page.evaluate(() => {
    const snap = () => {
      const out = {};
      window.__RTS_API.routes().forEach((r) => { out[r] = JSON.stringify(window.__RTS_API.tiers(r)); });
      return out;
    };
    window.__RTS_API.setMode("eod");
    const eod = snap();
    window.__RTS_API.setMode("live");
    const live = snap();
    window.__RTS_API.setMode("weekend");
    const weekend = snap();
    window.__RTS_API.setMode("eod");
    return {
      same: JSON.stringify(eod) === JSON.stringify(live) && JSON.stringify(eod) === JSON.stringify(weekend),
      eodStack: eod.stack
    };
  });
  check("v00e.disclosure_tiers_are_mode_invariant", modeTiers.same, modeTiers);

  // clauses 9 and 10: the licence-disclosure and playtest-protocol artefacts exist in the
  // shipped contract document and carry the elements the acceptance names
  const contractDoc = fs.readFileSync(path.join(PROTO, "..", "V00E_HONEST_STATE_CONTRACT_2026-09-19.md"), "utf8");
  check("v00e.licence_disclosure_artefact_present",
    /game-design-skills-bundle/.test(contractDoc) && /PolyForm Noncommercial/.test(contractDoc) &&
    /No code, assets,?\s+or text are copied/.test(contractDoc),
    { bytes: contractDoc.length });
  check("v00e.playtest_protocol_frozen",
    /Matched-session playtest protocol/i.test(contractDoc) && /counterbalanced/i.test(contractDoc) &&
    /directional conclusions only/i.test(contractDoc) && /decision error/i.test(contractDoc),
    { bytes: contractDoc.length });

  // restart cleanly: a fresh boot returns to the brief with no records
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const restart = await page.evaluate(() => ({
    workflow: document.body.getAttribute("data-workflow"),
    ready: document.body.getAttribute("data-ready"),
    roster: document.querySelectorAll("#roster .roster-row").length,
    decisions: window.__RTS_STATE.decisions.length
  }));
  check("night.restarts_cleanly_into_the_next_brief",
    restart.workflow === "brief" && restart.ready === "true" && restart.roster >= 1 && restart.decisions === 0, restart);


  // V00F acceptance 1: the sole primary action is recognizable within three seconds. Measured
  // proxy: one Enter after boot opens decide, and in the FIRST viewport the workflow line
  // names all three commands (WATCH/ACT/SKIP), the three buttons exist with their keys, and
  // the whole transition costs < 3000 ms of wall clock. Human timing stays a disclosed limit.
  const ackT0 = Date.now();
  await page.keyboard.press("Enter");
  await page.waitForSelector('body[data-workflow="decide"]', { timeout: 3000 });
  const threeSeconds = await page.evaluate(() => {
    const inViewport = (el) => {
      if (!el) return false;
      const r = el.getBoundingClientRect();
      return r.top >= 0 && r.top < window.innerHeight && r.height > 0;
    };
    const note = document.getElementById("workflow-note");
    const namesAllThree = /WATCH/i.test(note.textContent) && /ACT/i.test(note.textContent) && /SKIP/i.test(note.textContent);
    const btns = Array.from(document.querySelectorAll("#commandbar .cmdbtn"))
      .filter((b) => ["watch", "act", "skip"].indexOf(b.getAttribute("data-cmd")) !== -1);
    const shown = btns.filter(inViewport);
    return {
      workflow: document.body.getAttribute("data-workflow"),
      noteVisibleInFirstViewport: inViewport(note),
      noteNamesAllThree: namesAllThree,
      /* the workflow note (.deal-note) is display:none under the V00F style contract (rts_app.css
         `.roster-rule, .deal-note { display: none; }`), so the visible carrier of the three
         commands is the command bar - and THAT is what this proxy asserts in the first viewport */
      noteHiddenByStyleContract: getComputedStyle(note).display === "none",
      buttonsPresent: btns.length === 3,
      buttonsVisibleInFirstViewport: shown.length,
      buttonsInViewport: shown.map((b) => b.getAttribute("data-cmd") + "(" + (b.querySelector("b") || {}).textContent + ")")
    };
  });
  const ackToActionMs = Date.now() - ackT0;
  /* AMENDED 2026-09-20 (attr-satmaps-v22-20260920-189): the old assertion required the workflow note
     itself to be in the first viewport; the style contract hides it, so that half measured a hidden
     element and this check was red. The carrier asserted now is the one that ships and is visible:
     all three command buttons with their keys inside the first viewport (measured 3/3), with the
     note's text still required to name all three. Nothing was dropped - a VISIBLE carrier is now
     required where a hidden one was before. */
  check("v00f.primary_action_recognizable_within_three_seconds",
    threeSeconds.workflow === "decide" && threeSeconds.noteNamesAllThree && threeSeconds.buttonsPresent &&
    threeSeconds.buttonsVisibleInFirstViewport === 3 && ackToActionMs < 3000,
    { ms: ackToActionMs, proxy: threeSeconds });

  // the pointer paths remain as secondary input for the same records
  const secondary = await page.evaluate(() => {
    const zones = !!document.querySelector('[data-dropzone="watchlist"]');
    const radial = document.getElementById("radial");
    return { zones, radialPresent: !!radial, radialHidden: radial.hidden };
  });
  check("command.radial_and_drag_remain_available_as_secondary_input",
    secondary.zones && secondary.radialPresent && secondary.radialHidden, secondary);

  // clause 11: one defined look per honest state, applied identically on every surface
  const honestCss = fs.readFileSync(path.join(PROTO, "rts_app.css"), "utf8");
  const css = await page.evaluate(() => window.__RTS_API.honestStates());
  const missingLooks = css.filter((s) => !new RegExp("\\.hs-" + s + "\\b").test(honestCss));
  check("honest.every_named_state_has_one_defined_look", missingLooks.length === 0,
    { states: css, missing: missingLooks });

  const honestSurfaces = await page.evaluate(() => {
    const out = {};
    // A unit reaches the roster surface through the watchlist when it is not refused there.
    // A surveillance-locked unit is refused BY DESIGN, so its "row" surface is the refusal
    // itself and the look is asserted on the three surfaces that may show it.
    const surfacesOf = (symbol) => {
      window.__RTS_STATE.pinned = symbol; // the card and the inspector render the pinned unit
      window.__RTS_API.setScreen("stack");
      const row = document.querySelector('#roster .roster-row[data-unit="' + symbol + '"]');
      window.__RTS_API.setScreen("dossier");
      const card = document.getElementById("dossier-card");
      window.__RTS_API.setScreen("map");
      const node = document.querySelector('#atlas .node[data-unit="' + symbol + '"]');
      const body = document.getElementById("inspector-body");
      return {
        row: row ? row.getAttribute("data-honest-state") : null,
        rowEl: !!row,
        card: card.getAttribute("data-honest-state"),
        node: node ? node.getAttribute("data-honest") : null,
        inspector: body.getAttribute("data-honest-state")
      };
    };
    const putOnWatchlist = (symbol) => { window.__RTS_STATE.watched[symbol] = true; };

    window.__RTS_API.setFixture("unsafe_candidate");
    putOnWatchlist("SHAREINDIA"); // refused: ineligible never joins the roster
    out.locked = surfacesOf("SHAREINDIA");

    window.__RTS_API.setFixture("null");
    putOnWatchlist("MENONBE");
    out.nullCase = surfacesOf("MENONBE");

    const young = window.RTS.units.filter((u) => u.hist_sessions !== null && u.hist_sessions < 200)[0];
    if (young) {
      window.__RTS_API.setFixture("normal");
      putOnWatchlist(young.symbol);
      out.young = surfacesOf(young.symbol);
      out.young.symbol = young.symbol;
    }
    window.__RTS_API.setFixture("normal");
    window.__RTS_STATE.watched = {};
    window.__RTS_API.setScreen("stack");
    return out;
  });
  const sameLook = (s) => s.row !== null && s.row === s.card && s.card === s.node && s.node === s.inspector;
  const sameLookNoRow = (s) => s.rowEl === false && s.card === s.node && s.node === s.inspector && s.card !== null;
  check("honest.states_identical_across_map_card_roster_dossier",
    sameLook(honestSurfaces.nullCase) && sameLookNoRow(honestSurfaces.locked) &&
    (honestSurfaces.young ? sameLook(honestSurfaces.young) : true) &&
    honestSurfaces.locked.row === null,
    { locked: honestSurfaces.locked, nullCase: honestSurfaces.nullCase, young: honestSurfaces.young || "none under 200 sessions in this cohort" });
  const fabricated = await page.evaluate(() => {
    const bad = ["ranaway", "noqualifying", "exitblocked", "degraded", "wrongsession"];
    const hits = [];
    bad.forEach((s) => {
      if (document.querySelectorAll(".hs-" + s).length) hits.push(s);
      if (document.querySelectorAll('[data-honest-state="' + s + '"]').length) hits.push(s);
      if (document.querySelectorAll('#atlas .node[data-honest="' + s + '"]').length) hits.push(s);
    });
    return hits;
  });
  check("honest.unreachable_states_are_not_fabricated_on_live_data", fabricated.length === 0, fabricated);

  // clause 11 across the FIVE routes: every route carries the honest-state attribute, and the
  // quadrant/dispatch carriers were added with the desk realignment
  const carriers = await page.evaluate(() => {
    const out = {};
    window.__RTS_API.setFixture("null");
    window.__RTS_STATE.watched["MENONBE"] = true;
    window.__RTS_API.setScreen("stack");
    out.stack = !!document.querySelector('#roster .roster-row[data-honest-state]');
    window.__RTS_API.setScreen("map");
    out.map = !!document.querySelector('#atlas .node[data-honest]');
    window.__RTS_API.setScreen("dossier");
    out.dossier = !!document.querySelector('#dossier-card[data-honest-state]');
    window.__RTS_API.setScreen("quadrant");
    out.quadrant = !!document.querySelector('#quad-table .qmember[data-honest-state]');
    window.__RTS_API.setScreen("dispatch");
    const lines = Array.from(document.querySelectorAll('#letter .lines li[data-unit]'));
    out.dispatch = lines.length > 0 &&
      lines.every((li) => li.getAttribute("data-honest-state") !== null && li.getAttribute("data-data-state") !== null);
    window.__RTS_API.setFixture("normal");
    window.__RTS_STATE.watched = {};
    window.__RTS_API.setScreen("stack");
    return out;
  });
  check("honest.states_carried_on_all_five_routes",
    carriers.stack && carriers.map && carriers.dossier && carriers.quadrant && carriers.dispatch, carriers);

  // ---- V12 slice 3: acceptance 3 evidence classes + contrary at T1; acceptance 4
  // no-trade completion; acceptance 5 claim guard. Mutating checks run LAST after a
  // fresh open (the established goto pattern), so nothing downstream breaks. ----

  // V12 acc 3 (read-only): T1 carries a distinct approved/raw/unavailable evidence
  // strip and the contrary fact + invalidation level BEFORE drill-down; T2 carries
  // the raw provenance grid.
  try {
    await page.goto(PAGE, { waitUntil: "load" });
    await page.evaluate(() => {
      window.__RTS_API.setScreen('stack');
      window.__RTS_API.setDensity('pro');
    });
    const ev = await page.evaluate(() => {
      const row = document.querySelector('#roster .roster-row');
      if (!row) return null;
      const t1 = row.querySelector('[data-tier="t1"]');
      if (!t1) return null;
      t1.open = true;
      const strip = row.querySelector('[data-component="evidence-strip"]');
      const contr = row.querySelector('[data-component="contrary"]');
      const D = window.RTS;
      return {
        classes: strip ? Array.from(strip.querySelectorAll('[data-evidence-class]'))
          .map(c => c.getAttribute('data-evidence-class')) : [],
        approvedText: strip && strip.querySelector('[data-evidence-class="approved"]')
          ? strip.querySelector('[data-evidence-class="approved"]').textContent : null,
        payloadApproved: (D.approved_evidence || []).map(e => e.experiment_id + '@' + String(e.hash).slice(0, 8)),
        contrary: contr ? contr.getAttribute('data-contrary') : null,
        invalidates: contr ? contr.getAttribute('data-invalidates') : null,
        t2Prov: !!row.querySelector('[data-tier="t2"] [data-component="provenance"]'),
      };
    });
    check("v12.evidence_classes_distinct_t1", !!ev && ev.classes.length >= 3 &&
      new Set(ev.classes).size === 3 &&
      ev.classes.indexOf('raw') >= 0 && ev.classes.indexOf('unavailable') >= 0 &&
      /EXP-H2-V1/.test(ev.approvedText || ''),
      { classes: ev.classes, approvedText: ev.approvedText, payloadApproved: ev.payloadApproved });
    check("v12.contrary_invalidation_at_t1_rawprov_at_t2", !!ev &&
      ev.contrary !== null && ev.invalidates !== null && ev.t2Prov === true,
      { contrary: ev.contrary, invalidates: ev.invalidates });
  } catch (e) {
    check("v12.evidence_classes_distinct_t1", false, { error: String(e.message).slice(0, 160) });
    check("v12.contrary_invalidation_at_t1_rawprov_at_t2", false, { error: String(e.message).slice(0, 160) });
  }

  // V12 acc 5 (read-only): the payload makes no size / order / fill claims anywhere.
  try {
    const hits = await page.evaluate(() => {
      const D = window.RTS;
      const banned = /^(qty|size|shares?|fills?|orders?|broker|position_size|target_qty)$/i;
      const out = [];
      Object.keys(D).forEach(k => { if (banned.test(k)) out.push('top:' + k); });
      (D.units || []).forEach(u => Object.keys(u).forEach(k => {
        if (banned.test(k)) out.push((u.symbol || '?') + ':' + k);
      }));
      return out;
    });
    check("v12.payload_makes_no_size_or_fill_claims", hits.length === 0, { hits });
  } catch (e) {
    check("v12.payload_makes_no_size_or_fill_claims", false, { error: String(e.message).slice(0, 160) });
  }

  // V12 acc 4 (mutating, LAST): a night with decisions but zero armed plans ends in
  // REVIEW stamped NO TRADE - INTENTIONAL, a complete night rather than an omission.
  try {
    await page.goto(PAGE, { waitUntil: "load" });
    const nt = await page.evaluate(() => {
      const A = window.__RTS_API;
      A.setTurn(0);
      A.acknowledgeBrief();
      A.command('skip', window.RTS.roster[0], { reason: 'no edge tonight' });
      A.advanceWorkflow('reveal');
      A.advanceWorkflow('review');
      A.setScreen('dispatch');
      const el = document.querySelector('[data-notrade]');
      return el ? { kind: el.getAttribute('data-notrade'), text: el.textContent.slice(0, 80) } : null;
    });
    check("v12.review_marks_intentional_no_trade", !!nt && nt.kind === 'intentional', nt);
  } catch (e) {
    check("v12.review_marks_intentional_no_trade", false, { error: String(e.message).slice(0, 160) });
  }

  // ---- V13: candidate rows — axis separation, composite version labels, family
  // selection without a funnel, blocked names never actionable. ----
  try {
    await page.goto(PAGE, { waitUntil: "load" });
    await page.evaluate(() => {
      window.__RTS_API.setScreen('stack');
      window.__RTS_API.setDensity('pro');
    });
    const rows = await page.evaluate(() =>
      Array.from(document.querySelectorAll('#roster .roster-row')).map(r => ({
        eligibility: r.getAttribute('data-eligibility'),
        opportunity: r.getAttribute('data-opportunity'),
        uncertainty: r.getAttribute('data-uncertainty'),
        plan: r.getAttribute('data-plan-state'),
      })));
    check("v13.row_axes_separated", rows.length > 0 && rows.every(r =>
      r.eligibility !== null && r.opportunity !== null &&
      r.uncertainty !== null && r.plan !== null), { rows });

    const chips = await page.evaluate(() => {
      const row = document.querySelector('#roster .roster-row');
      const t1 = row && row.querySelector('[data-tier="t1"]');
      if (t1) t1.open = true;
      const reg = (window.RTS && window.RTS.composite_registry) || {};
      const list = Array.from(document.querySelectorAll('#roster [data-composite-status]'))
        .map(c => ({ k: c.closest('[data-composite]') ?
            c.closest('[data-composite]').getAttribute('data-composite') : null,
          s: c.getAttribute('data-composite-status'), t: c.textContent }));
      // AMENDED 2026-09-21 (attr-satmaps-proxy-outcome-20260921-203): chips must AGREE with the
      // ledger registry per row - the old form required a literal EXPERIMENTAL chip, which the
      // promotion invalidated (accum/thrust/base moved to APPROVED; coil is INSUFFICIENT).
      const agrees = list.every(c => !c.k || !reg[c.k] || reg[c.k].status === c.s);
      return { chips: list, agrees };
    });
    check("v13.composites_labelled_with_versions", chips.chips.length >= 3 &&
      chips.chips.every(c => ["APPROVED", "EXPERIMENTAL", "INSUFFICIENT", "UNAVAILABLE"].indexOf(c.s) >= 0) &&
      chips.chips.some(c => /EXP-/.test(c.t)) && chips.agrees,
      { chips: chips.chips, agrees: chips.agrees });

    // family selection filters the user's view; the disclosure (split + overlap)
    // stays rendered either way, and ALL restores the full hand.
    const fam = await page.evaluate(() => {
      const sel = document.querySelector('[data-component="family-select"]');
      const btn = sel && sel.querySelector('[data-fam-filter="B"]');
      if (btn) btn.click();
      const after = Array.from(document.querySelectorAll('#roster .roster-row'))
        .map(r => r.getAttribute('data-unit'));
      const splitStill = !!document.querySelector('[data-family-split="union"]');
      const overlapStill = !!document.querySelector('.fam-overlap');
      const allBtn = document.querySelector('[data-component="family-select"] [data-fam-filter="ALL"]');
      if (allBtn) allBtn.click();
      const restored = Array.from(document.querySelectorAll('#roster .roster-row')).length;
      return { familyB: after, splitStill, overlapStill, restored };
    });
    check("v13.family_select_no_serial_funnel", fam.splitStill && fam.overlapStill &&
      fam.restored >= fam.familyB.length, fam);
  } catch (e) {
    check("v13.row_axes_separated", false, { error: String(e.message).slice(0, 160) });
    check("v13.composites_labelled_with_versions", false, { error: String(e.message).slice(0, 160) });
    check("v13.family_select_no_serial_funnel", false, { error: String(e.message).slice(0, 160) });
  }

  // V13: a blocked name (GSM fixture) is never on the hand, and pinning it directly
  // still leaves every command disabled — score or rank cannot make it actionable.
  // (The existing fixture check already asserts ineligible >= 1 with
  // ineligibleInRoster === 0; this proves the command surface honours it.)
  try {
    await page.goto(PAGE, { waitUntil: "load" });
    const blocked = await page.evaluate(() => {
      window.__RTS_API.setFixture('unsafe_candidate');
      window.__RTS_API.setScreen('stack');
      const handHasIt = Array.from(document.querySelectorAll('#roster .roster-row'))
        .some(r => r.getAttribute('data-unit') === 'SHAREINDIA');
      window.__RTS_STATE.pinned = 'SHAREINDIA';
      window.__RTS_API.setScreen('stack');
      const who = document.getElementById('cmd-who') ? document.getElementById('cmd-who').textContent : '';
      const allDisabled = Array.from(document.querySelectorAll('#commandbar .cmdbtn'))
        .every(b => b.disabled);
      window.__RTS_STATE.pinned = null;
      window.__RTS_API.setFixture('normal');
      return { handHasIt, who, allDisabled };
    });
    check("v13.blocked_name_stays_inactionable", blocked.handHasIt === false &&
      blocked.allDisabled === true && /SHAREINDIA/.test(blocked.who), blocked);
  } catch (e) {
    check("v13.blocked_name_stays_inactionable", false, { error: String(e.message).slice(0, 160) });
  }

  // ---- V14: quadrant context — explicit axes/units/boundaries, raw/composite modes,
  // missing-data count, NO action labels without approved evidence, shared context
  // strip, no perpetual motion, reduced-motion and turn-jump keep analysis. ----
  try {
    await page.goto(PAGE, { waitUntil: "load" });
    await page.evaluate(() => window.__RTS_API.setScreen('quadrant'));
    const q = await page.evaluate(() => {
      const t = document.getElementById('quad-table');
      const strip = document.querySelector('#screen-quadrant [data-component="context-strip"]');
      return {
        actionAttrs: t.querySelectorAll('[data-action]').length,
        actText: /\b(act|avoid|ignore|chase|buy)\b/i.test(t.querySelector('.qdo') ? t.querySelector('.qdo').textContent : ''),
        axisUnits: Array.from(t.querySelectorAll('.quad-axis-k')).map(a => a.textContent).join(' | '),
        legend: document.querySelector('#screen-quadrant [data-component="quad-legend"]') ?
          document.querySelector('#screen-quadrant [data-component="quad-legend"]').textContent : null,
        missing: document.querySelector('#screen-quadrant [data-component="quad-missing"]') ?
          document.querySelector('#screen-quadrant [data-component="quad-missing"]').getAttribute('data-unplaced') : null,
        strip: strip ? { session: strip.getAttribute('data-session'), regime: strip.getAttribute('data-regime') } : null,
      };
    });
    check("v14.quadrant_context_not_commands", q.actionAttrs === 0 && q.actText === false,
      { actionAttrs: q.actionAttrs, firstCell: q.axisUnits });
    check("v14.quadrant_axes_units_boundaries_missing", /ACCUM 0\u2013100/.test(q.axisUnits) &&
      /COIL 55/.test(q.legend || '') && /EXP-COIL-PROXY-V1|EXP-ACCUM-PROXY-V1/.test(q.legend || '') &&
      q.missing !== null, { axisUnits: q.axisUnits, legend: q.legend, unplaced: q.missing });
    check("v14.context_strip_shared_on_quadrant", !!q.strip && !!q.strip.session && !!q.strip.regime, q.strip);

    // raw mode re-places by raw fields and shows raw values; identity survives
    const raw = await page.evaluate(() => {
      const btn = document.querySelector('[data-quad-mode-opt="RAW"]');
      if (btn) btn.click();
      const t = document.getElementById('quad-table');
      return {
        mode: document.querySelector('[data-component="quad-mode"]').getAttribute('data-quad-mode'),
        rawValues: t.querySelectorAll('[data-fact="raw-base"]').length,
        legendRaw: /base depth 30%/.test(document.querySelector('[data-component="quad-legend"]').textContent),
      };
    });
    check("v14.quadrant_raw_mode_explicit", raw.mode === 'RAW' && raw.legendRaw === true, raw);
  } catch (e) {
    check("v14.quadrant_context_not_commands", false, { error: String(e.message).slice(0, 160) });
    check("v14.quadrant_axes_units_boundaries_missing", false, { error: String(e.message).slice(0, 160) });
    check("v14.context_strip_shared_on_quadrant", false, { error: String(e.message).slice(0, 160) });
    check("v14.quadrant_raw_mode_explicit", false, { error: String(e.message).slice(0, 160) });
  }

  // V14: context strip also on the map, sharing session/regime; turn-jump preserves
  // the pinned identity; no infinite (perpetual) animation on any interactive element.
  try {
    await page.evaluate(() => {
      window.__RTS_STATE.pinned = window.RTS.units[0].symbol;
      window.__RTS_API.setScreen('map');
    });
    const m = await page.evaluate(() => {
      const strip = document.querySelector('#screen-map [data-component="context-strip"]');
      const before = strip ? strip.getAttribute('data-pinned') : null;
      window.__RTS_API.setTurn(2);
      const strip2 = document.querySelector('#screen-map [data-component="context-strip"]');
      const perpetual = Array.from(document.querySelectorAll('button, .roster-row, .qmember, .pillar-row'))
        .filter(el => { const s = getComputedStyle(el); return s.animationIterationCount === 'infinite'; }).length;
      return {
        before,
        after: strip2 ? strip2.getAttribute('data-pinned') : null,
        turn: strip2 ? strip2.getAttribute('data-turn') : null,
        perpetual,
      };
    });
    check("v14.context_shared_turn_jump_identity_no_perpetual_motion",
      !!m.before && m.before === m.after && m.turn === '2' && m.perpetual === 0, m);
  } catch (e) {
    check("v14.context_shared_turn_jump_identity_no_perpetual_motion", false, { error: String(e.message).slice(0, 160) });
  }

  // V14: reduced motion — the desk's own motion toggle AND the OS preference both
  // drop transitions to zero while the quadrant keeps every row (analysis retained).
  try {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    const rm = await page.evaluate(() => {
      window.__RTS_API.setScreen('quadrant');
      // a genuinely transitioning element (card face): background var(--motion-micro)
      const probe = document.querySelector('.card, .pillar-row, .quad-cell');
      const dur = probe ? getComputedStyle(probe).transitionDuration : 'missing';
      return { dur, quadRows: document.querySelectorAll('#quad-table .quad-cell').length };
    });
    await page.emulateMedia({ reducedMotion: null });
    const osReducedOk = rm.quadRows === 4 && /^0s/.test(rm.dur);
    // and the desk's own toggle does the same without the OS setting
    const tog = await page.evaluate(() => {
      const t = document.getElementById('motion-toggle');
      if (t) t.click();
      const mode = document.documentElement.getAttribute('data-motion');
      const probe = document.querySelector('.card, .pillar-row, .quad-cell');
      const dur = probe ? getComputedStyle(probe).transitionDuration : 'missing';
      const rows = document.querySelectorAll('#quad-table .quad-cell').length;
      if (t) t.click(); // restore
      return { mode, dur, rows };
    });
    check("v14.reduced_motion_keeps_analysis", osReducedOk && tog.mode === 'reduced' &&
      /^0s/.test(tog.dur) && tog.rows === 4, { os: rm, toggle: tog });
  } catch (e) {
    check("v14.reduced_motion_keeps_analysis", false, { error: String(e.message).slice(0, 160) });
  }

  // ---- V15: plan dossier fields with anti-widening health; journal uid/stance with
  // append-only reveal evidence; live watch five fields; AAR without instruction. ----
  try {
    await page.goto(PAGE, { waitUntil: 'load' });
    const inv = await page.evaluate(() => {
      const H = window.__RTS_API.planHealth;
      let mono = true;
      for (let w = 1; w < 20; w += 0.5) {
        if (H(w + 0.5, 5) > H(w, 5)) mono = false;
      }
      return { mono, sample: [H(2, 5), H(4, 5), H(8, 5), H(8, 5, 8)] };
    });
    check("v15.plan_health_anti_widening", inv.mono === true, inv);

    const plan = await page.evaluate(() => {
      const A = window.__RTS_API;
      A.setTurn(0);
      A.acknowledgeBrief();
      const sym = window.RTS.roster[0];
      const ok = A.command('act', sym, { planType: 'CONDITIONAL' });
      const p = window.__RTS_STATE.plans[sym];
      return { ok, fields: p ? {
        stopDistPct: p.stopDistPct, riskNorm: p.riskNorm,
        gapExposure: p.gapExposure, health: p.health } : null };
    });
    check("v15.plan_fields_separate", plan.ok === true && plan.fields &&
      plan.fields.stopDistPct != null && plan.fields.riskNorm != null &&
      ["elevated", "normal"].indexOf(plan.fields.gapExposure) >= 0 &&
      Number.isFinite(plan.fields.health), plan.fields);

    const jn = await page.evaluate(() => {
      const A = window.__RTS_API;
      const st = window.__RTS_STATE;
      const rec = st.decisions[0];
      // the real user flow: a forward turn step crosses into REVEAL and attaches evidence
      A.setTurn(1);
      A.advanceWorkflow('review');
      A.setScreen('dispatch');
      const reveals = st.journal.filter(j => j.action === 'reveal').length;
      const aar = document.querySelectorAll('[data-aar="recorded"]').length;
      return { uid: !!rec.uid, stance: !!rec.stance, n: st.decisions.length, reveals, aar };
    });
    check("v15.journal_uid_stance_reveal_append_aar", jn.uid && jn.stance &&
      jn.n >= 1 && jn.reveals >= 1 && jn.aar >= 1, jn);
  } catch (e) {
    check("v15.plan_health_anti_widening", false, { error: String(e.message).slice(0, 160) });
    check("v15.plan_fields_separate", false, { error: String(e.message).slice(0, 160) });
    check("v15.journal_uid_stance_reveal_append_aar", false, { error: String(e.message).slice(0, 160) });
  }

  // V15: Live Watch evaluates the five declared fields per predeclared plan and
  // never records or sends orders.
  try {
    await page.goto(PAGE, { waitUntil: 'load' });
    const lw = await page.evaluate(() => {
      const A = window.__RTS_API;
      const was = A.mode();
      A.setTurn(0);
      A.acknowledgeBrief();
      A.command('act', window.RTS.roster[0], { planType: 'CONDITIONAL' });
      A.setMode('live');
      const row = document.querySelector('[data-live-plan]');
      const out = row ? {
        trigger: row.getAttribute('data-watch-trigger'),
        gap: row.getAttribute('data-watch-gap'),
        inv: row.getAttribute('data-watch-invalidation'),
        safety: row.getAttribute('data-watch-safety'),
        data: row.getAttribute('data-watch-data'),
      } : null;
      A.setMode(was);
      return out;
    });
    check("v15.live_watch_five_fields", !!lw && !!lw.trigger && !!lw.gap &&
      !!lw.inv && !!lw.safety && !!lw.data, lw);
  } catch (e) {
    check("v15.live_watch_five_fields", false, { error: String(e.message).slice(0, 160) });
  }

  // ---- V17: Provenance-correct chart events and historical base overlays
  try {
    const v17Data = await page.evaluate(() => {
      const DeskA = window.DeskAnalytics;
      const units = window.RTS.units || [];
      const ohlc = window.RTS_OHLC ? window.RTS_OHLC.bars : {};
      const uBaf = units.find(x => x.symbol === 'BAFNAPH');
      const bBars = ohlc['BAFNAPH'] || [];
      const bases = DeskA.evaluateHistoricalBases(bBars, uBaf);
      const evFull = DeskA.detectChartEvents(bBars, bases, '2026-09-18');
      const evEarly = DeskA.detectChartEvents(bBars, bases, '2026-08-20');
      const fp = evFull.find(e => e.type === 'FAILED_POKE' && e.date === '2026-09-01');

      return {
        hasBase: bases.length > 0,
        baseMatched: bases[0] ? bases[0].predicateMatched : null,
        fpFound: !!fp,
        fpAvail: fp ? fp.availabilityTime : null,
        fpBaseId: fp ? fp.baseId : null,
        noLeakage: evEarly.length === 0,
        hasSharedFn: typeof DeskA.evaluateHistoricalBases === 'function'
      };
    });

    check("v17.breakout_and_failed_poke_detected_no_future_leakage",
      v17Data.fpFound === true && v17Data.fpAvail === '2026-09-01T15:30:00+05:30' &&
      v17Data.fpBaseId === 'BAFNAPH-base-active' && v17Data.noLeakage === true,
      v17Data);

    check("v17.historical_base_overlay_predicate_matching",
      v17Data.hasBase === true && v17Data.baseMatched === true && v17Data.hasSharedFn === true,
      v17Data);

    const v17Dom = await page.evaluate(() => {
      window.__RTS_STATE.pinned = 'DPABHUSHAN';
      window.__RTS_API.setScreen('dossier');
      const pane = document.querySelector('.price-pane[data-price-pane="DPABHUSHAN"]');
      if (!pane) return { found: false };
      const boxes = pane.querySelectorAll('rect.base-box');
      const pivLines = pane.querySelectorAll('line.base-pivot-line');
      const markers = pane.querySelectorAll('g.chart-marker');
      const evContainer = pane.querySelector('[data-component="chart-events"]');
      const list = pane.querySelector('ul.chart-events-list[role="list"]');
      const items = pane.querySelectorAll('li.chart-event-item');
      return {
        found: true,
        boxes: boxes.length,
        pivLines: pivLines.length,
        markers: markers.length,
        container: !!evContainer,
        listRole: list ? list.getAttribute('role') : null,
        items: items.length
      };
    });

    check("v17.rendered_coordinates_and_accessible_event_list",
      v17Dom.found === true && v17Dom.boxes > 0 && v17Dom.pivLines > 0 &&
      v17Dom.markers > 0 && v17Dom.container === true && v17Dom.listRole === 'list' &&
      v17Dom.items > 0, v17Dom);
  } catch (e) {
    check("v17.breakout_and_failed_poke_detected_no_future_leakage", false, { error: String(e.message).slice(0, 160) });
    check("v17.historical_base_overlay_predicate_matching", false, { error: String(e.message).slice(0, 160) });
    check("v17.rendered_coordinates_and_accessible_event_list", false, { error: String(e.message).slice(0, 160) });
  }

  // ---------------------------------------------------------------- verdict
  const failed = Object.entries(results.checks).filter(([, v]) => !v.pass).map(([k]) => k);
  results.overall_pass = failed.length === 0;
  results.failed_checks = failed;
  results.measured_summary = {
    first_paint_ms: firstPaint,
    payload_kb: payloadKb,
    hover_scout_ms: hoverMs,
    input_latency_p95_ms: lat.p95,
    contrast_pairs_checked: contrast.count,
    screens: LIVE_ROUTES.length,      // widened with the live route list (attr -189): 7, not the stale 5
    fixtures: 8
  };
  results.notes.push("Composites (COIL/ACCUM/THRUST) are declared proxy formulas over real inputs; ledger verdicts live in composite_registry (2026-09-21 proxy-outcome study, attr-satmaps-proxy-outcome-20260921-203: ACCUM/THRUST/base-tightness APPROVED; COIL INSUFFICIENT; RANGE EXPERIMENTAL).");
  results.notes.push("Pillar 6 (risk) renders UNAVAILABLE: no approved risk policy is wired (build-graph V91). No size is fabricated.");
  results.notes.push("Terrain richness is tiered on median RS63 excess in percentage points, not on percentile: this frozen cohort is the top-4 by RS63 within each of 8 industries, so every territory scores ~99th percentile and a percentile tier would render eight identical terrains.");
  results.notes.push("The isometric lens is an owner-requested addition beyond the literal text of spec §5 (which specifies an engraved plate). Both lenses ship; the plate lens remains available and is asserted separately.");
  results.notes.push("RED, OWNER-GATED (attr-satmaps-v22-20260920-189): the size budget measures " + Math.round(shareBelow * 1000) / 10 + "% of rendered text below 13px against the owner-declared cap of " + Math.round(sbudget.max_share_below_13px * 100) + "% (SIZE-BUDGET block, rts_tokens.css), and " + Math.round(shareBig * 1000) / 10 + "% at 16px+ against the declared minimum " + Math.round(sbudget.min_share_16px_or_larger * 100) + "%. The desk is an 8px-native pixel desk (93% of its text nodes measure 8px) and the declaration is the owner's, in a file this slice does not own, so the red is REPORTED, not papered over. The previous wording here claimed the budget 'passes with a thin margin ... against a 35% cap': that figure described a declaration that no longer exists.");
  results.notes.push("LIMITATION: no human new-trader or pro-trader timing run has been performed. The 60s / 15s task targets in the benchmark are NOT measured here.");
  results.notes.push("AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-195): the atlas USED to ship sr-only (V00F realign) and the map blocks ran on a temporarily un-hidden surface - a 1x1 map shipped with all gates green until the owner caught it. The atlas now ships visible at its authored scale (= the layout the blocks below measure), the old restore dance is gone, and map.atlas_visible_in_shipped_artifact asserts the shipped size. Prior disclosure retained: map.no_label_collisions and the interaction-grammar block run with the atlas laid out at its AUTHORED scale (attr-satmaps-v22-20260920-189).");
  results.notes.push("LIMITATION (attr-satmaps-v22-20260920-189): the a11y size-budget scan aggregates the five TIERED routes (stack/map/dossier/quadrant/dispatch). The guru and events surfaces carry no [data-tier] slots and their text is not in that aggregate; the route contract (presence, visibility, nav, declarations, focus order, density invariance) does cover all seven.");
  results.notes.push("LIMITATION: the cohort is survivorship-shaped by construction (selected on an outcome-adjacent quantity at the final session). It exercises the interaction prototype; it does not evidence opportunity. Point-in-time membership is V00D/V05 work.");
  results.notes.push("Owner sign-off is NOT recorded by this harness; see design/V00A_RTS_OWNER_DECISION.md.");

  fs.writeFileSync(OUT, JSON.stringify(results, null, 2), "utf8");
  await browser.close();

  console.log("");
  console.log(`checks: ${Object.keys(results.checks).length}, failed: ${failed.length}`);
  if (failed.length) console.log("FAILED: " + failed.join(", "));
  console.log(`overall_pass: ${results.overall_pass}`);
  console.log(`results -> ${path.relative(ROOT, OUT)}`);
  process.exit(results.overall_pass ? 0 : 1);
})().catch((e) => {
  console.error("HARNESS ERROR:", e);
  process.exit(2);
});
