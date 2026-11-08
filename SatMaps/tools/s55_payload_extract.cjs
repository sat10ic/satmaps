"use strict";
// S-55 payload extractor: pull window.DATA JSON out of a built artifact.
// Usage: node tools/s55_payload_extract.cjs <artifact.html> <out.json>
// Attribution-ID: attr-satmaps-s55-ep-event-board-20261004-sub01
const fs = require("fs");
const { payload } = require("./root_s41_cold_review.cjs");
const source = process.argv[2];
const out = process.argv[3];
if (!source || !out) { console.error("usage: node s55_payload_extract.cjs <artifact.html> <out.json>"); process.exit(2); }
const data = payload(source);
fs.writeFileSync(out, JSON.stringify(data));
const ep = data.epBoard || {};
console.log(JSON.stringify({
  artifact: source, out, session: data.session,
  epBoardStatus: ep.status || "absent",
  epEvents: ep.counts ? ep.counts.events : null,
  cohort: data.ipoRadar ? data.ipoRadar.cohort.length : 0,
  bytesOut: fs.statSync(out).size,
}));
