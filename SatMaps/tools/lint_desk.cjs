// tools/lint_desk.cjs - V04 clause 3: named lint + module-size limits on enumerated files.
//
//   node tools/lint_desk.cjs
//
// Writes design/build/lint_report.json (pass, violations[]) and exits non-zero on violation.
// Exceptions live in design/lint_exceptions.json: { "rule": { "file": "recorded reason" } } —
// an exception needs a reason string, never an arbitrary count.
"use strict";
const path = require("path");
const fs = require("fs");
const { execSync } = require("child_process");
const SATMAPS = path.resolve(__dirname, "..");
const PROTO = path.join(SATMAPS, "design", "prototype");

// named per-file size budgets (bytes). Raise a budget by editing here + recording why in the
// commit — never by deleting the limit.
const SIZE_BUDGETS = {
  "rts_game.js": 140000,
  "rts_atlas.js": 32000,
  "rts_app.css": 48000,
  "rts_tokens.css": 14000,
  "rts_data.js": 160000,
  "modules/desk_contracts.js": 8000
};

const RULE_FILES = [
  "rts_game.js", "rts_atlas.js", "rts_data.js",
  "modules/desk_contracts.js"
];
const CSS_NO_RAW_HEX = ["rts_app.css"];

const violations = [];
function violate(rule, file, detail) { violations.push({ rule, file, detail }); }

// syntax (node --check) for every enumerated js file
for (const f of Object.keys(SIZE_BUDGETS)) {
  if (!f.endsWith(".js")) continue;
  const p = path.join(PROTO, f);
  if (!fs.existsSync(p)) { violate("exists", f, "enumerated file missing"); continue; }
  try { execSync(`node --check "${p}"`, { stdio: "pipe" }); }
  catch (e) { violate("syntax", f, String(e.stderr || e.message).slice(0, 200)); }
  const bytes = fs.statSync(p).size;
  if (bytes > SIZE_BUDGETS[f]) violate("size", f, bytes + " > budget " + SIZE_BUDGETS[f]);
}

// no raw hex in rts_app.css (token layer is the single colour source)
const cssPath = path.join(PROTO, "rts_app.css");
const css = fs.readFileSync(cssPath, "utf8");
const hexHits = css.split("\n").map((line, i) => ({ line: i + 1, t: line }))
  .filter((l) => /#[0-9a-fA-F]{3,8}\b/.test(l.t));
hexHits.forEach((h) => violate("no_raw_hex", "rts_app.css:" + h.line, h.t.trim().slice(0, 90)));

// no http(s) URLs in prototype js/css (offline contract). The w3.org SVG namespace constant
// is an XML identifier, never fetched, and is allowed.
for (const f of RULE_FILES.concat(CSS_NO_RAW_HEX)) {
  const p = path.join(PROTO, f);
  if (!fs.existsSync(p)) continue;
  const text = fs.readFileSync(p, "utf8");
  const hits = text.split("\n").map((line, i) => ({ i: i + 1, t: line }))
    .filter((l) => /https?:\/\/(?!www\.w3\.org)/.test(l.t));
  hits.forEach((h) => violate("offline_no_urls", f + ":" + h.i, h.t.trim().slice(0, 90)));
}

// no console.log in the app modules (announce()/aria-live is the user channel)
for (const f of ["rts_game.js", "modules/desk_contracts.js"]) {
  const p = path.join(PROTO, f);
  const text = fs.readFileSync(p, "utf8");
  text.split("\n").forEach((line, i) => {
    if (/console\.log\(/.test(line)) violate("no_console_log", f + ":" + (i + 1), line.trim().slice(0, 90));
  });
}

// recorded exceptions
const excPath = path.join(SATMAPS, "design", "lint_exceptions.json");
let exceptions = {};
if (fs.existsSync(excPath)) {
  exceptions = JSON.parse(fs.readFileSync(excPath, "utf8"));
  for (const rule of Object.keys(exceptions)) {
    for (const file of Object.keys(exceptions[rule])) {
      const reason = exceptions[rule][file];
      if (!reason || typeof reason !== "string") violate("exception_needs_reason", file, rule);
      for (let i = violations.length - 1; i >= 0; i--) {
        if (violations[i].rule === rule && violations[i].file.startsWith(file)) {
          violations.splice(i, 1);
        }
      }
    }
  }
}

const pass = violations.length === 0;
const report = {
  attribution_id: "attr-satmaps-v04-lint-20260920-101",
  pass,
  budgets: SIZE_BUDGETS,
  violations,
  exceptions_file: fs.existsSync(excPath) ? "design/lint_exceptions.json" : null
};
fs.mkdirSync(path.join(SATMAPS, "design", "build"), { recursive: true });
fs.writeFileSync(path.join(SATMAPS, "design", "build", "lint_report.json"),
  JSON.stringify(report, null, 1) + "\n");
console.log("lint pass:", pass, "| violations:", violations.length);
violations.forEach((x) => console.log("  -", x.rule, x.file, "::", x.detail));
process.exit(pass ? 0 : 1);
