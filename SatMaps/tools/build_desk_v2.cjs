"use strict";
/**
 * tools/build_desk_v2.cjs - deterministic offline bundle for the Desk v2 greenfield presentation.
 * (build-graph node PRESENTATION_ADAPTER acceptance 4.)
 *
 * What it does
 *   1. reads design/desk_v2/desk_v2.src.html (the authored v2 entry),
 *   2. inlines ONLY v2 sources under design/desk_v2/** plus the five AUDITED payload stores
 *      (design/prototype/rts_data.js, rts_metrics.js, rts_histories.js, rts_ohlc.js, rts_events.js)
 *      which are consumed as DATA through the v2 adapters, plus the declared v2 DATA ARTIFACTS
 *      (design/data/v2_colour_scales.json - the fixed colour-scale artifact, inlined verbatim as
 *      `window.DeskV2ColourScales`; see DATA_ARTIFACTS). Every v2 stylesheet the entry links
 *      (desk_v2.css for the tokens/shell block, styles/*.css for the view slices) is concatenated
 *      into ONE <style> element, so the built page always carries exactly one stylesheet (the
 *      structure gate asserts document.styleSheets.length === 1) while each node keeps one CSS file,
 *   3. refuses - before writing anything - any reference to a legacy PRESENTATION file
 *      (rts_game.js, rts_game.html, rts_app.css, rts_tokens.css, rts_atlas.js, rts_guru.js,
 *      rts_intraday.js, legacy modules/desk_*.js) or any path escaping the permitted set, and refuses
 *      to inline the same file twice,
 *   4. writes design/desk_v2/desk_v2.html plus a deterministic manifest of every inlined module
 *      (design/desk_v2/desk_v2.manifest.json: sorted, sha256, no timestamps),
 *   5. builds twice and asserts the two outputs are byte-identical, then smoke-tests the bundle in
 *      headless Chromium: boots, ready, four workspace tabs, ZERO non-file network requests and
 *      ZERO page errors, with no legacy global presentation state present.
 *
 *   node tools/build_desk_v2.cjs [--twice] [--no-smoke] < /dev/null
 */
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");

const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const V2 = path.join(SATMAPS, "design", "desk_v2");
const SRC = path.join(V2, "desk_v2.src.html");
const OUT = path.join(V2, "desk_v2.html");
const MANIFEST = path.join(V2, "desk_v2.manifest.json");

/* The ONLY legacy-named files permitted, and only as data. */
const PAYLOAD_STORES = ["rts_data.js", "rts_metrics.js", "rts_histories.js", "rts_ohlc.js", "rts_events.js"]
  .map((f) => path.join(SATMAPS, "design", "prototype", f));

/* Declared v2 DATA ARTIFACTS - authored JSON under design/data/, inlined VERBATIM as data (never
   re-authored, never re-derived, never re-formatted). Extended 2026-09-21 with the fixed
   colour-scale artifact for the HEAT_FLAT_HERO node: the heat hero must consume
   design/data/v2_colour_scales.json exactly as that artifact declares it, so the bundle carries the
   artifact's own bytes inside one `window.DeskV2ColourScales = <json>;` script. Each entry names the
   entry-html reference, the resolved path, the emitted global and the manifest kind; the guard below
   still refuses every other out-of-tree path, and each declared artifact must be inlined exactly
   once (a missing or duplicated one refuses the build). */
const DATA_ARTIFACTS = [{
  rel: "../../data/v2_colour_scales.json",
  abs: path.join(SATMAPS, "design", "data", "v2_colour_scales.json"),
  global: "DeskV2ColourScales",
  kind: "v2 data artifact (colour scales)"
}];

/* Legacy presentation files: never inlined, never referenced, in any form. The desk_v2 modules are
   v2 sources (they live under design/desk_v2/ and are permitted); the legacy desk modules all live
   under a `modules/` directory and are named explicitly below. */
const PROHIBITED_BASENAMES = ["rts_game.js", "rts_game.html", "rts_app.css", "rts_tokens.css",
  "rts_atlas.js", "rts_guru.js", "rts_guru_signals.js", "rts_intraday.js",
  "desk_analytics.js", "desk_chrome.js", "desk_contracts.js", "desk_events.js", "desk_gameplay.js",
  "desk_guru.js", "desk_intraday.js", "desk_intraday_engine.js", "desk_p0.js", "desk_tiers.js"];
const PROHIBITED_DIRS = ["modules"];
const PROHIBITED_TOKENS = ["rts_game", "rts_app", "rts_tokens", "rts_atlas", "rts_guru", "rts_intraday",
  "modules/desk_", "desk_chrome", "desk_analytics", "desk_tiers", "desk_contracts", "desk_p0",
  "desk_gameplay", "desk_events", "desk_guru", "desk_intraday"];

function sha(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }
function insideV2(abs) {
  const rel = path.relative(V2, abs);
  return rel !== "" && !rel.startsWith("..") && !path.isAbsolute(rel);
}
/* the stylesheet link forms this entry may use (`<link rel="stylesheet" href="x">` / `... />`) */
const LINK_RE = /<link rel="stylesheet" href="([^"]+)"\s*\/?>|<link rel="stylesheet" href="([^"]+)"><\/link>/g;
function resolveRef(rel) {
  return typeof rel === "string" && rel.startsWith("..")
    ? path.resolve(SATMAPS, "design", "prototype", rel.replace(/^\.\.\//, "").replace(/^prototype[\\/]/, ""))
    : (rel.startsWith("/") ? path.resolve(SATMAPS, rel.slice(1)) : path.resolve(V2, rel));
}
function guard(rel, abs) {
  const base = path.basename(abs).toLowerCase();
  const relPosix = abs.split(path.sep).join("/");
  /* A legacy `modules/` directory (design/prototype/modules/desk_*.js) is prohibited. The v2 tree
     owns its own modules/ directory (design/desk_v2/modules/chart.js is a v2 source, permitted by
     the scope check below), so the directory ban applies only outside design/desk_v2/; the explicit
     legacy basenames stay banned everywhere. */
  const inProhibitedDir = !insideV2(abs) &&
    PROHIBITED_DIRS.some((d) => relPosix.indexOf("/" + d + "/") !== -1 || relPosix.indexOf("/" + d + "\\") !== -1);
  if (PROHIBITED_BASENAMES.indexOf(base) !== -1 || inProhibitedDir) {
    throw new Error("REFUSED: " + rel + " is a legacy presentation file; the v2 bundle must not inline it");
  }
  const isPayload = PAYLOAD_STORES.indexOf(abs) !== -1;
  const isArtifact = DATA_ARTIFACTS.some((a) => a.abs === abs);
  if (!isPayload && !isArtifact && !insideV2(abs)) {
    throw new Error("REFUSED: " + rel + " resolves outside design/desk_v2/ (" + abs +
      "); only v2 sources, the five audited payload stores and the declared v2 data artifacts may be inlined");
  }
  if (!fs.existsSync(abs)) throw new Error("REFUSED: referenced file does not exist: " + rel + " (" + abs + ")");
  if (fs.statSync(abs).size === 0) throw new Error("REFUSED: referenced file is empty: " + rel);
  return { abs, isPayload, isArtifact, base };
}

function build() {
  const src = fs.readFileSync(SRC, "utf8");
  const inlined = [];
  const seen = {};

  function take(rel, kind) {
    const g = guard(rel, resolveRef(rel));
    const key = g.abs;
    if (seen[key]) throw new Error("REFUSED: " + rel + " is inlined more than once (already inlined as " + seen[key] + ")");
    seen[key] = rel;
    const bytes = fs.readFileSync(g.abs);
    inlined.push({
      file: path.relative(SATMAPS, g.abs).split(path.sep).join("/"),
      kind: g.isPayload ? "payload-store (data)" : kind,
      bytes: bytes.length,
      sha256: sha(bytes)
    });
    return bytes.toString("utf8");
  }

  /* ALL v2 stylesheets are concatenated into ONE <style> element, emitted at the position of the
     first stylesheet link. The built page must carry exactly one stylesheet (see
     tests/test_v2_structure.cjs: "exactly one stylesheet is present"), while the CSS sources stay
     one file per node owner (desk_v2.css for the shell/tokens, styles/*.css for the view slices). */
  const styleRefs = [];
  src.replace(LINK_RE, (m, a, b) => { styleRefs.push(a || b); return m; });
  const styleText = styleRefs.map((rel) => take(rel, "v2 stylesheet")).join("\n");
  let styleEmitted = false;
  let html = src.replace(LINK_RE, (m, a, b) => {
    if (styleEmitted) return "";
    styleEmitted = true;
    return "<style>\n" + styleText + "\n</style>";
  });

  /* declared v2 DATA ARTIFACTS: JSON inlined byte-for-byte into one assignment script. The tag form
     is `<script src="<ref>" data-dv2-json="<Global>"></script>`; the reference must be a declared
     artifact and the JSON must parse (a broken artifact refuses the build rather than shipping). */
  const ARTIFACT_TAG_RE = /<script src="([^"]+)" data-dv2-json="([A-Za-z0-9_$]+)"><\/script>/g;
  let artifactsInlined = 0;
  html = html.replace(ARTIFACT_TAG_RE, (m, rel, globalName) => {
    const declared = DATA_ARTIFACTS.filter((a) => a.rel === rel && a.global === globalName)[0];
    if (!declared) {
      throw new Error("REFUSED: " + rel + " is not a declared v2 data artifact (see DATA_ARTIFACTS)");
    }
    const text = take(rel, declared.kind);
    let parsed;
    try { parsed = JSON.parse(text); } catch (e) {
      throw new Error("REFUSED: " + rel + " is not valid JSON: " + e.message);
    }
    if (!parsed || typeof parsed !== "object") throw new Error("REFUSED: " + rel + " does not describe a JSON object");
    artifactsInlined++;
    return "<script>window." + globalName + " = " + text.trim() + ";</script>";
  });
  if (artifactsInlined !== DATA_ARTIFACTS.length) {
    throw new Error("REFUSED: every declared v2 data artifact must be inlined exactly once (" +
      artifactsInlined + " of " + DATA_ARTIFACTS.length + ")");
  }

  html = html.replace(/<script src="([^"]+)"><\/script>/g,
    (m, rel) => "<script>\n" + take(rel, "v2 module") + "\n</script>");

  const leftover = html.match(/<script[^>]+src="|<link[^>]+stylesheet/g) || [];
  if (leftover.length) throw new Error("REFUSED: " + leftover.length + " external tag(s) survived inlining");

  const leaked = PROHIBITED_TOKENS.filter((t) => html.indexOf(t) !== -1);
  if (leaked.length) throw new Error("REFUSED: the bundle contains legacy presentation token(s): " + leaked.join(", "));

  inlined.sort((x, y) => (x.file < y.file ? -1 : 1));
  const payloadCount = inlined.filter((f) => f.kind === "payload-store (data)").length;
  const artifactCount = inlined.filter((f) => f.kind === "v2 data artifact (colour scales)").length;
  const manifest = {
    manifest_id: "satmaps.desk-v2-build",
    manifest_version: "1.0.0",
    built_by: "tools/build_desk_v2.cjs (build-graph node PRESENTATION_ADAPTER)",
    entry: "design/desk_v2/desk_v2.html",
    source: "design/desk_v2/desk_v2.src.html",
    offline: "self-contained single HTML; zero runtime network fetches",
    determinism: "byte-identical across builds of the same inputs; no timestamps in this manifest",
    presentation_boundary: "v2 modules under design/desk_v2/ only; the five audited payload stores and the declared v2 data artifacts (design/data/v2_colour_scales.json, inlined verbatim as window.DeskV2ColourScales) are inlined as DATA and read through design/desk_v2/adapters/payload_adapter.js and design/desk_v2/modules/heat_model.js; no legacy presentation file, stylesheet or renderer is inlined (the refusal list lives in tools/build_desk_v2.cjs)",
    inlined_files: inlined.length,
    payload_stores: payloadCount,
    data_artifacts: artifactCount,
    assets: inlined,
    output_bytes: Buffer.byteLength(html, "utf8"),
    output_sha256: sha(Buffer.from(html, "utf8"))
  };
  const manifestText = JSON.stringify(manifest, null, 1) + "\n";
  return { html, manifestText, files: inlined.length, bytes: manifest.output_bytes,
    outSha: manifest.output_sha256, manifestSha: sha(Buffer.from(manifestText, "utf8")) };
}

function write(result) {
  fs.writeFileSync(OUT, result.html, "utf8");
  fs.writeFileSync(MANIFEST, result.manifestText, "utf8");
}

async function smoke() {
  const { chromium } = require(path.join(NM, "playwright"));
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const net = [], errs = [];
  page.on("request", (r) => { if (!r.url().startsWith("file://")) net.push(r.url()); });
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + OUT.split(path.sep).join("/"), { waitUntil: "load" });
  let ready = true;
  try { await page.waitForSelector('body[data-desk-v2-ready="true"]', { timeout: 10000 }); }
  catch (e) { ready = false; }
  const summary = await page.evaluate(() => ({
    ready: document.body.getAttribute("data-desk-v2-ready"),
    tablist: document.querySelectorAll('[role="tablist"]').length,
    tabs: Array.from(document.querySelectorAll('[role="tab"]')).map((n) => n.textContent.trim().split("\n")[0]),
    payloadStores: ["RTS", "RTS_METRICS", "RTS_HISTORIES", "RTS_OHLC", "RTS_EVENTS"].filter((g) => !!window[g]).length,
    legacyGlobalState: typeof window.__RTS_STATE !== "undefined" || typeof window.__RTS_API !== "undefined",
    stylesheets: document.styleSheets.length,
    bodyPx: getComputedStyle(document.body).fontSize,
    storeFactory: typeof ((window.DeskV2 || {}).Store || {}).createStore
  }));
  await browser.close();
  return { ready, net, errs, summary };
}

(async () => {
  const twice = process.argv.indexOf("--twice") !== -1;
  const noSmoke = process.argv.indexOf("--no-smoke") !== -1;
  const first = build();
  const second = build();
  const identical = first.outSha === second.outSha && first.manifestText === second.manifestText;
  console.log("build -> design/desk_v2/desk_v2.html (" + first.bytes + " bytes, " + first.files + " files inlined, v2 sources + audited payload stores as data)");
  console.log("manifest -> design/desk_v2/desk_v2.manifest.json (sha256 " + first.manifestSha + ")");
  console.log("sha256(desk_v2.html) build#1 = " + first.outSha);
  console.log("sha256(desk_v2.html) build#2 = " + second.outSha);
  console.log("determinism: twice-build byte-identical: " + (identical ? "YES" : "NO") +
    " (manifest identical: " + (first.manifestText === second.manifestText ? "YES" : "NO") + ")");
  if (!identical) { console.error("NOT DETERMINISTIC"); process.exit(1); }
  if (!twice) console.log("(pass --twice for the two-build determinism contract; it runs on every build)");
  write(first);

  if (!noSmoke) {
    const s = await smoke();
    console.log("smoke: " + JSON.stringify(s.summary) + " network: " + s.net.length + " pageErrors: " + s.errs.length);
    if (!s.ready || s.net.length || s.errs.length || s.summary.tabs.length !== 4 ||
      s.summary.payloadStores !== 5 || s.summary.legacyGlobalState === true ||
      s.summary.bodyPx !== "16px" || s.summary.storeFactory !== "function") {
      console.error("SMOKE FAILED" + (s.errs.length ? ": " + s.errs[0] : "") + (s.net.length ? " network: " + s.net[0] : ""));
      process.exit(1);
    }
    console.log("smoke: offline bundle boots with zero network and zero page errors; four workspaces; no legacy global state");
  } else {
    console.log("smoke: skipped (--no-smoke)");
  }
  console.log("desk v2 build: OK");
})().catch((e) => { console.error(e && e.message ? e.message : e); process.exit(1); });
