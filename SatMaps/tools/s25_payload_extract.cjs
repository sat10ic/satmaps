"use strict";
// S-25 payload extractor: pull window.DATA JSON out of a built artifact.
// Usage: node tools/s25_payload_extract.cjs <artifact.html> <out.json>
// Reuses the shared brace-depth payload parser from tools/root_s41_cold_review.cjs
// (the same parser the accepted S-40 conservation used).
// Attribution-ID: attr-satmaps-s25-track-refresh-20261004-sub01
const fs = require("fs");
const { payload } = require("./root_s41_cold_review.cjs");
const source = process.argv[2];
const out = process.argv[3];
if (!source || !out) { console.error("usage: node s25_payload_extract.cjs <artifact.html> <out.json>"); process.exit(2); }
const data = payload(source);
fs.writeFileSync(out, JSON.stringify(data));
console.log(JSON.stringify({
  artifact: source, out, session: data.session,
  topLevelKeys: Object.keys(data).length,
  callScore: data.callScore || null,
  trackRecordEnd: data.trackRecord ? data.trackRecord.session_end : null,
  gzChars: typeof data.trackRecordGz === "string" ? data.trackRecordGz.length : null,
  rowCount: data.rows && Array.isArray(data.rows.data) ? data.rows.data.length : null,
  bytesOut: fs.statSync(out).size,
}));
