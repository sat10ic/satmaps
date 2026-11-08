#!/usr/bin/env node
/* tools/p8_preview.cjs — build a TEMP preview copy of the built artifact with the
 * CURRENT ui/ sources substituted in (SatMaps V1 redesign, Phase 8 proof step).
 *
 * Why this exists: the orchestrator owns the artifact write (build_theme_matrix.py).
 * A Phase 8 checkpoint must be measurable against the ui/ sources that are on disk
 * right now WITHOUT touching market_map_*.html. So this tool reads the artifact,
 * re-injects ui/css/app.css + ui/js/*.js through the same substitution the build
 * performs, and writes the result to a TEMP path outside the repo.
 *
 * Substitution map (mirrors build_theme_matrix.py's render step):
 *   1. first <style> .. </style>                 -> current builder CSS order
 *   2. the <script> blocks holding card.js, lab.js etc. -> same ui/js/*.js, matched by the
 *      file's own first line, so a bundle reorder cannot silently mis-substitute
 *   3. the icons data blob (window.SATMAPS_ICONS) -> regenerated from
 *      ui/icons.manifest.json + ui/icons/*.svg only when a manifest svg is absent
 *   4. the app.js block (starts `const DATA = window.DATA = `) -> ui/js/app.js with
 *      the artifact's own payload JSON text spliced back in verbatim (never
 *      re-serialized: float formatting must not drift)
 *   5. __ICON:name:size__ tokens -> inline svg, same rule as _inline_icons_into_shell
 *
 *   6. Matrix score option/help copy                 -> current shell copy
 * Usage:  node tools/p8_preview.cjs [artifact.html] [--out <path>]
 * Output: JSON on stdout {artifact, out, bytes, substitutions, fidelity, ok}
 * Exit:   0 = preview written and self-consistent, 1 = a fidelity check failed
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");

// The bundle order used by build_theme_matrix.py. Each entry is matched against a
// script block by the file's own leading text, so order here is documentation, not
// a positional contract.
const BUNDLE = [
  "ui/js/copy.js",
  "ui/js/icons.js",
  "ui/vendor/d3-hierarchy.min.js",
  "ui/vendor/lightweight-charts.standalone.production.js",
  "ui/js/indicators.js",
  "ui/js/levels.js",
  "ui/js/chart_tv.js",
  "ui/js/motion.js",
  "ui/js/heatmap.js",
  "ui/js/breadth_flow.js",
  "ui/js/breadth_command.js",
  "ui/js/today.js",
  "ui/js/lab.js",
  "ui/js/card.js",
];

const sha = (s) => crypto.createHash("sha256").update(s).digest("hex").slice(0, 16);
const read = (rel) => fs.readFileSync(path.join(REPO, rel), "utf8");
// The build writes the artifact through Python's write_text on Windows, so every
// newline in the artifact is CRLF while some ui/ sources are LF-only. Compare and
// substitute on the LF-normalised form so the fidelity flags mean "content differs",
// not "newline style differs".
const norm = (s) => s.replace(/\r\n/g, "\n");

function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

// every <script> .. </script> region, as {start, bodyStart, bodyEnd, end}
function scriptRegions(html) {
  const out = [];
  const open = /<script[^>]*>/g;
  let m;
  while ((m = open.exec(html))) {
    const bodyStart = m.index + m[0].length;
    const closeAt = html.indexOf("</script>", bodyStart);
    if (closeAt === -1) break;
    out.push({ start: m.index, tag: m[0], bodyStart, bodyEnd: closeAt, end: closeAt + "</script>".length });
    open.lastIndex = closeAt;
  }
  return out;
}

// The artifact's own payload JSON, taken verbatim (balanced-brace scan, string aware).
function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const at = html.indexOf(marker);
  if (at === -1) throw new Error("payload marker not found: " + marker);
  let i = at + marker.length;
  while (i < html.length && html[i] !== "{") i++;
  const start = i;
  let depth = 0, inStr = false, esc = false;
  for (; i < html.length; i++) {
    const c = html[i];
    if (inStr) {
      if (esc) esc = false;
      else if (c === "\\") esc = true;
      else if (c === '"') inStr = false;
      continue;
    }
    if (c === '"') inStr = true;
    else if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) { i++; break; } }
  }
  if (depth !== 0) throw new Error("payload JSON is not balanced");
  return html.slice(start, i);
}

function iconTable() {
  const man = JSON.parse(read("ui/icons.manifest.json"));
  const data = {};
  for (const ic of man.icons || []) {
    const p = path.join(REPO, ic.svgPath);
    if (!fs.existsSync(p)) throw new Error("manifest names a missing svg: " + ic.svgPath);
    data[String(ic.name)] = {
      svg: fs.readFileSync(p, "utf8").trim(),
      meaning: ic.meaning || "",
      ariaLabel: ic.ariaLabel === undefined ? null : ic.ariaLabel,
      decorative: !!ic.decorative,
    };
  }
  return { man, data };
}

// Same rule as build_theme_matrix.py::_inline_icons_into_shell (including
// _icon_root_attrs: the manifest root's painting attributes are carried forward,
// so the icon inherits currentColor instead of SVG's default black fill).
const ICON_OWNED = new Set(["class", "width", "height", "viewbox", "role", "aria-label", "aria-hidden", "focusable", "style", "id"]);
function iconRootAttrs(svg) {
  const m = /<svg\b([^>]*)>/i.exec(String(svg));
  if (!m) return "";
  const keep = [];
  const re = /([a-zA-Z-:]+)\s*=\s*"([^"]*)"/g;
  let a;
  while ((a = re.exec(m[1]))) {
    if (ICON_OWNED.has(a[1].toLowerCase())) continue;
    keep.push(`${a[1]}="${a[2]}"`);
  }
  return keep.length ? " " + keep.join(" ") : "";
}

function inlineIcons(html, data) {
  let unknown = [];
  const out = html.replace(/__ICON:([a-z0-9\-]+)(?::(\d+))?__/g, (_m, name, size) => {
    const rec = data[name];
    if (!rec) { unknown.push(name); return _m; }
    const px = size ? parseInt(size, 10) : 12;
    const a11y = rec.ariaLabel
      ? ` role="img" aria-label="${rec.ariaLabel}"`
      : ' aria-hidden="true" focusable="false"';
    const body0 = rec.svg;
    const body = body0.indexOf(">") !== -1 && body0.indexOf("</svg>") !== -1
      ? body0.slice(body0.indexOf(">") + 1, body0.lastIndexOf("</svg>"))
      : body0;
    return `<svg class="ic" width="${px}" height="${px}" viewBox="0 0 16 16"${iconRootAttrs(rec.svg)}${a11y} style="vertical-align:-0.14em;">${body}</svg>`;
  });
  if (unknown.length) throw new Error("shell asks for icons not in the manifest: " + [...new Set(unknown)].join(","));
  return out;
}

function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const artifactName = pos[0] || "market_map_2026-09-22.html";
  const artifactPath = path.isAbsolute(artifactName) ? artifactName : path.join(REPO, artifactName);
  if (!fs.existsSync(artifactPath)) throw new Error("artifact not found: " + artifactPath);
  const original = fs.readFileSync(artifactPath, "utf8");
  let html = original;
  const substitutions = [];

  // 1. stylesheet ------------------------------------------------------------
  {
    let css = read("ui/css/app.css");
    for (const rel of ["ui/css/hero.css", "ui/css/lab.css", "ui/css/live_facet.css"]) {
      if (fs.existsSync(path.join(REPO, rel))) css += "\n/* ---- " + path.basename(rel) + " ---- */\n" + read(rel);
    }
    const s = html.indexOf("<style>");
    const e = html.indexOf("</style>", s);
    if (s === -1 || e === -1) throw new Error("no <style> block in the artifact");
    const inside = html.slice(s + "<style>".length, e);
    const next = html.slice(0, s + "<style>".length) + "\n" + css + html.slice(e);
    const changed = norm(inside).trim() !== norm(css).trim();
    html = next;
    substitutions.push({ what: "builder CSS order: app.css + hero.css + lab.css + live_facet.css", bytes: css.length, embedded_sha: sha(norm(inside).trim()), current_sha: sha(norm(css).trim()), replaced: changed });
  }

  // 2 + 3. script bundle -----------------------------------------------------
  const { data: icons } = iconTable();
  const regions = scriptRegions(html);
  // Walk the blocks BACKWARDS: each substitution rewrites the string, so forward
  // iteration would shift every later block's offsets (that bug silently skipped
  // ui/js/card.js on the first run of this tool).
  for (const r of regions.slice().reverse()) {
    const body = html.slice(r.bodyStart, r.bodyEnd);
    if (body.indexOf("const DATA = window.DATA = ") !== -1) continue; // app.js, step 4
    // icons data blob
    if (/^\s*window\.SATMAPS_ICONS\s*=/.test(body)) {
      // the blob carries each svg as an escaped JSON string, so test the escaped form
      const missing = Object.keys(icons).filter((n) => {
        const esc = JSON.stringify(icons[n].svg).slice(1, -1);
        return body.indexOf(esc) === -1 && body.indexOf(icons[n].svg) === -1;
      });
      // regenerate only when the blob disagrees with the manifest (avoids float/escape drift)
      if (missing.length) {
        const blob = "window.SATMAPS_ICONS = " + JSON.stringify(icons) + ";";
        html = html.slice(0, r.bodyStart) + "\n" + blob + "\n" + html.slice(r.bodyEnd);
        substitutions.push({ what: "window.SATMAPS_ICONS", entries: Object.keys(icons).length, regenerated: true, missing_before: missing.length });
      } else {
        substitutions.push({ what: "window.SATMAPS_ICONS", entries: Object.keys(icons).length, regenerated: false, missing_before: 0 });
      }
      continue;
    }
    // a bundled ui/js file: match by its own first non-empty, non-comment line
    for (const rel of BUNDLE) {
      let txt;
      try { txt = read(rel); } catch (_) { continue; }
      const key = norm(txt).trim().slice(0, 40);
      if (norm(body).trim().slice(0, 40) !== key) continue;
      const replaced = norm(body).trim() !== norm(txt).trim();
      if (replaced) {
        html = html.slice(0, r.bodyStart) + "\n" + txt + "\n" + html.slice(r.bodyEnd);
      }
      substitutions.push({ what: rel, bytes: txt.length, embedded_sha: sha(norm(body).trim()), current_sha: sha(norm(txt).trim()), replaced });
      break;
    }
  }

  // 4. app.js + payload ------------------------------------------------------
  {
    const appjs = read("ui/js/app.js");
    const payload = extractPayload(html);
    const expected = "\n" + appjs.replace("__PAYLOAD_JSON__", payload) + "\n";
    const regions2 = scriptRegions(html);
    for (const r of regions2) {
      const body = html.slice(r.bodyStart, r.bodyEnd);
      if (body.indexOf("const DATA = window.DATA = ") === -1) continue;
      const replaced = norm(body).trim() !== norm(expected).trim();
      html = html.slice(0, r.bodyStart) + expected + html.slice(r.bodyEnd);
      substitutions.push({ what: "ui/js/app.js", bytes: appjs.length, payload_bytes: payload.length, embedded_sha: sha(norm(body).trim()), current_sha: sha(norm(expected).trim()), replaced });
      break;
    }
  }

  // 4b. apply the finite current Matrix shell-copy delta without rebuilding payload.
  {
    const shell = read("ui/html/shell.html");
    const scoreOption = /<option value="score">[^<]*<\/option>/.exec(shell);
    const scoreHelp = /<details class="muted" id="matrix-score-help">[\s\S]*?<\/details>/.exec(shell);
    if (!scoreOption || !scoreHelp) throw new Error("current shell score copy anchors are missing");
    const oldOption = /<option value="score">[^<]*<\/option>/;
    if (!oldOption.test(html)) throw new Error("artifact score option anchor is missing");
    html = html.replace(oldOption, scoreOption[0]);
    const existingScoreHelp = /<details class="muted" id="matrix-score-help">[\s\S]*?<\/details>/;
    if (existingScoreHelp.test(html)) {
      html = html.replace(existingScoreHelp, scoreHelp[0]);
    } else {
      const matrixClose = /(<div class="matrix-actions">[\s\S]*?<\/div>\s*)(<\/div>\s*<div id="matrix-rank-bump")/;
      if (!matrixClose.test(html)) throw new Error("artifact Matrix toolbar anchor is missing");
      html = html.replace(matrixClose, "$1" + scoreHelp[0] + "\n    $2");
    }
    substitutions.push({ what: "ui/html/shell.html Matrix score option/help", replaced: true });
  }

  // 5. static shell icon tokens ---------------------------------------------
  const beforeTokens = (html.match(/__ICON:[a-z0-9\-]+(?::\d+)?__/g) || []).length;
  html = inlineIcons(html, icons);

  // 5b. repaint the ALREADY-inlined static icons. The artifact's static markup was
  // inlined by an earlier build (before _icon_root_attrs existed), so its <svg
  // class="ic"> tags carry no painting attribute and would render black. The next
  // build applies the fix at token time; this applies the same fix in place, by
  // matching each inlined icon's body back to its manifest entry.
  const bodyToAttrs = new Map();
  for (const n of Object.keys(icons)) {
    const s = icons[n].svg;
    const i0 = s.indexOf(">"), i1 = s.lastIndexOf("</svg>");
    if (i0 === -1 || i1 === -1) continue;
    bodyToAttrs.set(s.slice(i0 + 1, i1), iconRootAttrs(s));
  }
  let repainted = 0;
  html = html.replace(/<svg class="ic"([^>]*)>([\s\S]*?)<\/svg>/g, (m, attrs, body) => {
    if (/currentColor/.test(attrs)) return m;
    const extra = bodyToAttrs.get(body);
    if (!extra) return m;
    repainted++;
    const patched = /viewBox="[^"]*"/.test(attrs)
      ? attrs.replace(/viewBox="[^"]*"/, (v) => v + extra)
      : attrs + extra;
    return `<svg class="ic"${patched}>${body}</svg>`;
  });
  substitutions.push({ what: "static inline <svg class=\"ic\"> repainted", repainted });

  // ---- fidelity checks ----------------------------------------------------
  const staleSources = substitutions.filter((s) => s.replaced).map((s) => s.what);
  const fidelity = {
    token_leftovers: (html.match(/__ICON:/g) || []).length,
    payload_placeholder_leftovers: (html.match(/__PAYLOAD_JSON__/g) || []).length,
    inline_svg_icons: (html.match(/<svg class="ic"/g) || []).length,
    inline_svg_icons_painted: (html.match(/<svg class="ic"[^>]*currentColor/g) || []).length,
    icon_tokens_inlined: beforeTokens,
    stale_sources_resubstituted: staleSources,
    sources_current_in_artifact: staleSources.length === 0,
  };

  const out = flags.out
    ? path.resolve(String(flags.out))
    : path.join(os.tmpdir(), `satmaps_p8_preview_${sha(html)}.html`);
  fs.writeFileSync(out, html, "utf8");

  const report = {
    artifact: path.basename(artifactPath),
    artifact_bytes: original.length,
    artifact_sha: sha(original),
    out,
    bytes: html.length,
    preview_sha: sha(html),
    substitutions,
    fidelity,
    replaced_any: substitutions.some((s) => s.replaced),
    ok: fidelity.token_leftovers === 0 && fidelity.payload_placeholder_leftovers === 0,
  };
  console.log(JSON.stringify(report, null, 1));
  process.exit(report.ok ? 0 : 1);
}

try { main(); } catch (e) { console.error("[p8_preview] ERROR: " + (e && e.message ? e.message : e)); process.exit(2); }
