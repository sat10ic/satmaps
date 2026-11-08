"use strict";
// S-40 payload extractor: pull window.DATA JSON out of a built artifact.
// Usage: node tools/s40_payload_extract.cjs <artifact.html> <out.json>
// Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
const fs = require("fs");
const { payload } = require("./root_s41_cold_review.cjs");
const source = process.argv[2];
const out = process.argv[3];
if (!source || !out) { console.error("usage: node s40_payload_extract.cjs <artifact.html> <out.json>"); process.exit(2); }
const data = payload(source);
fs.writeFileSync(out, JSON.stringify(data));
console.log(JSON.stringify({
  artifact: source, out, session: data.session,
  topLevelKeys: Object.keys(data).length,
  fz: (data.fzZone && (data.fzZone.names || [])) || null,
  rowCount: Array.isArray(data.rows) ? data.rows.length : null,
  bytesOut: fs.statSync(out).size,
}));
