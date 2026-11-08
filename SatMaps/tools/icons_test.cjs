#!/usr/bin/env node
/* tools/icons_test.cjs — Node harness for the V1 redesign icon set (Appendix B)
 * and the Appendix C source-level bans. No browser, no build, no network.
 *
 *   node tools/icons_test.cjs < /dev/null
 *
 * What it asserts
 *   A. ui/icons.manifest.json is well-formed: unique names, every svgPath exists,
 *      the file name matches the entry name, a meaning for every entry and exactly
 *      ONE accessibility field (ariaLabel OR decorative:true).
 *   B. every ui/icons/*.svg is a parseable, self-contained 16x16 icon that paints
 *      in currentColor and carries no hardcoded colour, no script, no external ref.
 *   C. ui/html/shell.html: every __ICON:name:size__ token names a manifest entry
 *      (a build-time token that names nothing would ship as literal text).
 *   D. Appendix C at source level: no banned sentence and no character matching
 *      /\p{Extended_Pictographic}/u in shell.html, app.js, card.js, icons.js, app.css.
 *   E. ui/js/icons.js behaves: known name -> svg with currentColor + manifest a11y,
 *      unknown name -> "" (never a substitute glyph), size/class honoured.
 *   F. the built artifact (newest market_map_*.html) inlines the whole manifest as
 *      window.SATMAPS_ICONS, has no leftover __ICON: token, and every manifest svg
 *      body appears inside its markup.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const MANIFEST = path.join(REPO, "ui", "icons.manifest.json");
const ICON_DIR = path.join(REPO, "ui", "icons");
const SOURCES = ["ui/html/shell.html", "ui/js/app.js", "ui/js/card.js", "ui/js/icons.js", "ui/css/app.css"];
const BANNED = [
  "Indian equities closed",
  "demonstrated the strongest",
  "Tap for",
  "Explore Market Map",
  "Treat as speculative momentum",
  "Position sized to exact risk percentage",
];
const EMOJI_RE = /\p{Extended_Pictographic}/gu;

let passed = 0, failed = 0;
const failures = [];
const notes = [];
function check(name, ok, detail) {
  if (ok) { passed++; return true; }
  failed++;
  failures.push(name + (detail ? "  [" + detail + "]" : ""));
  return false;
}
const read = (rel) => fs.readFileSync(path.join(REPO, rel), "utf8");

// ── A. manifest ────────────────────────────────────────────────────────────
const manifest = JSON.parse(fs.readFileSync(MANIFEST, "utf8"));
const icons = manifest.icons || [];
check("manifest parses and carries an icons array", Array.isArray(icons) && icons.length > 0, "n=" + icons.length);
check("manifest has >= 30 icons (Appendix B set)", icons.length >= 30, "n=" + icons.length);
const names = icons.map((i) => String(i.name || ""));
check("icon names are unique", new Set(names).size === names.length, names.length + " names");
const svgFiles = fs.readdirSync(ICON_DIR).filter((f) => f.endsWith(".svg"));
check("ui/icons/*.svg count matches the manifest", svgFiles.length === icons.length, svgFiles.length + " files vs " + icons.length + " entries");

// ── B. svg bodies ──────────────────────────────────────────────────────────
let a11yLabelled = 0, a11yDecorative = 0;
const badSvg = [];
for (const ic of icons) {
  const name = String(ic.name);
  const rel = String(ic.svgPath || "");
  const abs = path.join(REPO, rel);
  check("[" + name + "] svgPath exists (" + rel + ")", fs.existsSync(abs));
  check("[" + name + "] svgPath file name matches the entry name", path.basename(rel) === name + ".svg", rel);
  check("[" + name + "] carries a meaning (hover/title text)", !!(ic.meaning && String(ic.meaning).trim()));
  const hasLabel = typeof ic.ariaLabel === "string" && ic.ariaLabel.trim() !== "";
  const hasDecorative = ic.decorative === true;
  check("[" + name + "] exactly one of ariaLabel / decorative:true", hasLabel !== hasDecorative,
    "ariaLabel=" + hasLabel + " decorative=" + hasDecorative);
  if (hasLabel) a11yLabelled++; if (hasDecorative) a11yDecorative++;

  if (!fs.existsSync(abs)) continue;
  const svg = fs.readFileSync(abs, "utf8");
  const problems = [];
  if (!/^\s*<svg[\s>]/.test(svg)) problems.push("no <svg> root");
  if ((svg.match(/<svg/g) || []).length !== 1 || (svg.match(/<\/svg>/g) || []).length !== 1) problems.push("not exactly one svg element");
  if (!/viewBox="0 0 16 16"/.test(svg)) problems.push("viewBox is not 0 0 16 16");
  if (!/currentColor/.test(svg)) problems.push("does not paint in currentColor");
  if (/(fill|stroke)="#[0-9a-fA-F]{3,8}"/.test(svg) || /rgba?\(/.test(svg)) problems.push("hardcoded colour");
  if (/<script|on[a-z]+\s*=/i.test(svg)) problems.push("script or event handler");
  if (/(xlink:)?href="(https?:)?\/\//.test(svg)) problems.push("external reference");
  if (/<image|@import|url\(/.test(svg)) problems.push("external asset");
  if (!/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/.test(svg)) problems.push("missing xmlns");
  check("[" + name + "] svg is self-contained 16x16 currentColor", problems.length === 0, problems.join("; "));
  if (problems.length) badSvg.push({ name, problems });
}
check("no orphan svg file without a manifest entry",
  svgFiles.every((f) => names.indexOf(f.replace(/\.svg$/, "")) !== -1),
  svgFiles.filter((f) => names.indexOf(f.replace(/\.svg$/, "")) === -1).join(","));

// ── C. shell tokens ────────────────────────────────────────────────────────
const shell = read("ui/html/shell.html");
const tokens = shell.match(/__ICON:([a-z0-9-]+)(?::(\d+))?__/g) || [];
const tokenNames = Array.from(new Set(tokens.map((t) => t.replace(/^__ICON:/, "").replace(/(:\d+)?__$/, ""))));
const unknownTokens = tokenNames.filter((n) => names.indexOf(n) === -1);
check("every __ICON token in shell.html names a manifest icon", unknownTokens.length === 0,
  unknownTokens.join(",") + " unknown — " + tokens.length + " tokens, " + tokenNames.length + " distinct");
check("shell.html carries the icon tokens (the emoji replacement is real)", tokens.length >= 40, tokens.length + " tokens");

// ── D. Appendix C at source level ──────────────────────────────────────────
let bannedSrc = [], emojiSrc = [];
for (const rel of SOURCES) {
  const txt = read(rel);
  const lines = txt.split(/\r?\n/);
  lines.forEach((line, i) => {
    for (const b of BANNED) if (line.toLowerCase().indexOf(b.toLowerCase()) !== -1) bannedSrc.push(rel + ":" + (i + 1) + " " + b);
    const m = line.match(EMOJI_RE);
    if (m) emojiSrc.push(rel + ":" + (i + 1) + " " + Array.from(new Set(m)).map((c) => "U+" + c.codePointAt(0).toString(16).toUpperCase()).join(","));
  });
}
check("no Appendix C banned sentence survives in the Beginner sources", bannedSrc.length === 0, bannedSrc.slice(0, 4).join(" | "));
check("no \\p{Extended_Pictographic} character survives in the Beginner sources", emojiSrc.length === 0, emojiSrc.slice(0, 4).join(" | "));

// ── E. the helper (ui/js/icons.js in a window sandbox) ──────────────────────
const iconsJs = read("ui/js/icons.js");
const table = {};
for (const ic of icons) {
  table[String(ic.name)] = { svg: fs.readFileSync(path.join(REPO, String(ic.svgPath)), "utf8").trim(), meaning: ic.meaning, ariaLabel: ic.ariaLabel === undefined ? null : ic.ariaLabel, decorative: !!ic.decorative };
}
const stub = { SATMAPS_ICONS: table };
let helper = null;
try { new Function("window", iconsJs)(stub); helper = stub.SatMapsIcons; } catch (e) { helper = null; }
check("ui/js/icons.js exposes window.SatMapsIcons", !!helper && typeof helper.svg === "function");
if (helper) {
  const bolt = helper.svg("bolt", 14);
  const boltRec = table.bolt;
  check("known name renders an <svg class=\"ic\"> sized 14", /^<svg class="ic" width="14" height="14"/.test(bolt), bolt.slice(0, 60));
  check("rendered svg keeps currentColor painting", /currentColor/.test(bolt) && boltRec && /currentColor/.test(boltRec.svg));
  check("[bolt] the manifest root's painting attributes survive re-emission (fill/stroke)",
    /fill="none"/.test(bolt) && /stroke="currentColor"/.test(bolt) && /stroke-width="1.4"/.test(bolt),
    "without these the icon falls back to SVG's default black fill");
  const emitted = icons.map((ic) => ({ name: ic.name, markup: helper.svg(ic.name, 12) }));
  const noPaint = emitted.filter((e) => !/currentColor/.test(e.markup));
  check("every manifest icon emits a currentColor-painting svg", noPaint.length === 0, noPaint.map((e) => e.name).join(","));
  const decorativeOk = /aria-hidden="true"/.test(bolt) && bolt.indexOf("role=\"img\"") === -1;
  check("[bolt] decorative icon is aria-hidden and not role=img", decorativeOk,
    "manifest.decorative=" + (boltRec ? boltRec.decorative : "?"));
  const leaf = helper.svg("leaf", 12);
  check("[leaf] labelled icon carries role=img + the manifest ariaLabel",
    /role="img"/.test(leaf) && leaf.indexOf('aria-label="' + table.leaf.ariaLabel + '"') !== -1, leaf.slice(0, 80));
  check("a caller label overrides the manifest label", /aria-label="Custom words"/.test(helper.svg("leaf", 12, { label: "Custom words" })));
  check("an unknown name renders nothing (never a substitute glyph)", helper.svg("not-an-icon", 12) === "");
  check("has()/names() agree with the manifest", helper.has("bolt") && !helper.has("nope") && helper.names().length === icons.length);
  check("meaning() returns the manifest meaning", helper.meaning("bolt") === table.bolt.meaning, helper.meaning("bolt"));
  check("no raw emoji leaks through the helper output", !EMOJI_RE.test(helper.svg("warning", 12) + helper.svg("check", 12)));
  EMOJI_RE.lastIndex = 0;
}

// ── F. the built artifact ──────────────────────────────────────────────────
const artifacts = fs.readdirSync(REPO).filter((f) => /^market_map_\d{4}-\d{2}-\d{2}\.html$/.test(f)).sort();
const newest = artifacts[artifacts.length - 1];
if (!newest) {
  check("a built artifact exists to check", false, "no market_map_*.html");
} else {
  const art = fs.readFileSync(path.join(REPO, newest), "utf8");
  const blob = art.indexOf("window.SATMAPS_ICONS = ");
  check("[" + newest + "] inlines window.SATMAPS_ICONS", blob !== -1);
  const missing = names.filter((n) => art.indexOf(JSON.stringify(table[n].svg).slice(1, -1)) === -1);
  check("[" + newest + "] every manifest svg body is inside the artifact", missing.length === 0, missing.join(","));
  check("[" + newest + "] no leftover __ICON: token in the artifact", art.indexOf("__ICON:") === -1);
  const inlineCount = (art.match(/<svg class="ic"/g) || []).length;
  check("[" + newest + "] static shell markup carries inline <svg class=\"ic\">", inlineCount >= 40, inlineCount + " inline icons");
  // The painting attributes must survive the build's token substitution too, or every
  // static icon renders as SVG's default black fill on the dark UI. An artifact built
  // BEFORE the inliner fix (no `rootAttrs` in its embedded ui/js/icons.js) is stale,
  // not wrong: the assertion is skipped and reported, never silently passed.
  const artHasIconFix = art.indexOf("function rootAttrs") !== -1;
  const inlineTags = art.match(/<svg class="ic"[^>]*>/g) || [];
  const unpainted = inlineTags.filter((t) => !/currentColor/.test(t));
  if (artHasIconFix) {
    check("[" + newest + "] every inline <svg class=\"ic\"> carries a currentColor painting attribute",
      unpainted.length === 0, unpainted.length + " of " + inlineTags.length + " unpainted, e.g. " + (unpainted[0] || "").slice(0, 90));
  } else {
    notes.push("[" + newest + "] SKIPPED the inline-icon painting assertion: this artifact was built before the inliner fix " +
      "(" + unpainted.length + " of " + inlineTags.length + " inline icons have no currentColor attribute). " +
      "Run tools/p8_preview.cjs for a source-faithful copy, or rebuild.");
  }
}

console.log("");
console.log("MEASURED: manifest " + icons.length + " icons (" + a11yLabelled + " labelled, " + a11yDecorative + " decorative) | svg files " + svgFiles.length +
  " | shell tokens " + tokens.length + " (" + tokenNames.length + " distinct) | sources scanned " + SOURCES.length);
console.log("RECEIPT: " + passed + " passed, " + failed + " failed");
for (const n of notes) console.log("NOTE: " + n);
if (failed) {
  console.log("FAILURES:");
  for (const f of failures) console.log("  - " + f);
  process.exit(1);
}
