"use strict";
// S-51 rows diagnostic: locate the exact leaf where payload(artifact).rows
// differs from the parsed candidate/baseline files (JSON roundtrip artifacts).
// Usage: node tools/s51_rows_diag.cjs <artifact.html>
const fs = require("fs");
const path = require("path");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const art = path.resolve(process.argv[2]);
const cur = payload(art);
const cand = JSON.parse(fs.readFileSync(path.join(root, "views/audit/s51/candidate_payload.json"), "utf8"));
const base = JSON.parse(fs.readFileSync(path.join(root, "views/audit/s50/candidate_payload.json"), "utf8"));

function describe(v) {
  if (typeof v === "number") {
    if (Number.isNaN(v)) return "NaN";
    if (!Number.isFinite(v)) return String(v);
    if (Object.is(v, -0)) return "-0";
    return String(v);
  }
  if (v === null) return "null";
  if (typeof v === "string") return "str(" + (v.length > 30 ? v.slice(0, 30) + "…" : v) + ")";
  return typeof v;
}

function walk(a, b, p, out) {
  if (out.length >= 25) return;
  const ta = Object.prototype.toString.call(a);
  const tb = Object.prototype.toString.call(b);
  if (ta !== tb) { out.push([p.join("/"), "type " + ta + " vs " + tb]); return; }
  if (a === b && !Object.is(a, -0)) { if (Object.is(a, b)) return; }
  if (typeof a === "number" || typeof a === "string" || a === null || typeof a === "boolean") {
    if (!Object.is(a, b)) out.push([p.join("/"), describe(a) + " vs " + describe(b)]);
    return;
  }
  if (Array.isArray(a)) {
    if (a.length !== b.length) { out.push([p.join("/"), "len " + a.length + " vs " + b.length]); return; }
    for (let i = 0; i < a.length && out.length < 25; i++) walk(a[i], b[i], p.concat(String(i)), out);
    return;
  }
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  for (const k of keys) {
    if (out.length >= 25) return;
    if (!(k in a)) { out.push([p.concat(k).join("/"), "<missing> vs " + describe(b[k])]); continue; }
    if (!(k in b)) { out.push([p.concat(k).join("/"), describe(a[k]) + " vs <missing>"]); continue; }
    walk(a[k], b[k], p.concat(k), out);
  }
}

for (const [name, other] of [["vs s51 candidate file", cand], ["vs s50 baseline file", base]]) {
  const out = [];
  walk(cur.rows, other.rows, ["rows"], out);
  console.log("=== rows " + name + ": " + out.length + " diff(s) ===");
  for (const [p, d] of out.slice(0, 25)) console.log(" ", p, "->", d);
}

// also rows vs rows direct (artifact payload only) for non-determinism check
const cur2 = payload(art);
console.log("payload non-deterministic across two reads?", JSON.stringify(cur2) === JSON.stringify(cur));
