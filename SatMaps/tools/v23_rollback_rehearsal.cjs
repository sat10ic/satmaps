// tools/v23_rollback_rehearsal.cjs - V23: rehearsed rollback of the release artifact AND the
// saved-state schema, with the release gate asserted on both the drifted candidate and the restore.
// attribution-id: attr-satmaps-v23-20260920-187
//
// Build-graph node V23 (design/BUILD_GRAPH_V2.md sec V23):
//   "Rollback restores the prior artifact and the saved-state schema."
//
// What this rehearses - real files, the product's own migrator, nothing synthesised beyond the
// declared rehearsal marker:
//   1. SNAPSHOT  the release artifact (design/build/desk.html) is sha-verified against its build
//      manifest and copied to design/release/rollback/desk_prior.html - the rollback target.
//      The prior-release record (design/release/rollback/release_prior.json) pins the artifact,
//      the build manifest, the saved-state schema version and the fixture shas at rehearsal time.
//   2. CUTOVER   a CANDIDATE (the release artifact plus ONE declared rehearsal marker comment) is
//      swapped in; the release gate (artifact sha === manifest output_sha256) is asserted to FAIL
//      on the candidate, so a drifted cutover cannot ship silently.
//   3. ROLLBACK  the prior artifact is restored over the candidate; the release gate passes again,
//      the restored file is byte-identical to the snapshot, and the artifact path is left exactly
//      as found (sha re-checked after the rehearsal).
//   4. BOOT      the restored artifact is loaded offline (file://) in chromium: body[data-ready],
//      zero network requests, zero page errors, file unchanged by the boot.
//   5. SCHEMA    the saved-state schema is rolled back with the product's migrator
//      (tools/v23_migration_check.cjs): v3 -> v2 parks every field v2 cannot hold in
//      _legacy["3->2"] (declared, verbatim - never dropped), re-forwarding v2 -> v3 returns the
//      exact v3 document, the same rollback + re-forward on the desk's CAPTURED record set loses
//      nothing, and an unknown schema version is refused (fail closed).
//
// NAMED ABSENCE: the repo keeps no earlier RELEASE artifact (V23 is the first release closure;
// design/build/replay holds DATA snapshots, not artifacts), so the rollback target is the
// artifact snapshot taken at the start of this rehearsal. The rehearsal proves the rollback
// MECHANISM (swap, drift detection, sha-verified restore, offline boot) and the schema rollback;
// it does not claim a historical release was restored.
//
//   node tools/v23_rollback_rehearsal.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const M = require("./v23_migration_check.cjs");

const ARTIFACT = path.join(SATMAPS, "design", "build", "desk.html");
const BUILD_MANIFEST = path.join(SATMAPS, "design", "build", "manifest.json");
const ROLLDIR = path.join(SATMAPS, "design", "release", "rollback");
const PRIOR = path.join(ROLLDIR, "desk_prior.html");
const PRIOR_JSON = path.join(ROLLDIR, "release_prior.json");
const RESULTS = path.join(ROLLDIR, "v23_rollback_results.json");
const FIXDIR = path.join(SATMAPS, "design", "release", "fixtures");

const MARKER = "\n<!-- V23 ROLLBACK REHEARSAL CANDIDATE MARKER - never a release artifact -->\n";

let pass = 0, fail = 0;
const failures = [], proofs = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; proofs.push(msg); }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function sha(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }

/* canonical JSON equality + superset (no-loss) helpers - same semantics as the migration tool */
function isPlainObject(v) { return !!v && typeof v === "object" && !Array.isArray(v); }
function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
function canon(v) {
  if (Array.isArray(v)) return "[" + v.map(canon).join(",") + "]";
  if (isPlainObject(v)) return "{" + Object.keys(v).sort().map((k) => JSON.stringify(k) + ":" + canon(v[k])).join(",") + "}";
  return JSON.stringify(v);
}
function eq(a, b) { return canon(a) === canon(b); }
function strip(doc) { const c = M.deepClone(doc); delete c._migrated; delete c._legacy; return c; }
function noLoss(before, after) {
  const missing = [];
  (function walk(b, a, p) {
    if (Array.isArray(b)) { b.forEach((x, i) => walk(x, Array.isArray(a) ? a[i] : undefined, p + "[" + i + "]")); return; }
    if (isPlainObject(b)) { Object.keys(b).forEach((k) => walk(b[k], isPlainObject(a) ? a[k] : undefined, p + "." + k)); return; }
    if (a === undefined || JSON.stringify(a) !== JSON.stringify(b)) missing.push(p);
  })(before, after, "");
  return missing;
}
function eachAt(doc, spec, fn) {
  const p = /^plans\[\]\.(\w+)$/.exec(spec);
  if (p) { Object.keys(doc.plans || {}).forEach((sym) => fn(doc.plans[sym], p[1], "plans", sym)); return; }
  const m = /^(\w+)\[\]\.(\w+)$/.exec(spec);
  if (m) { (doc[m[1]] || []).forEach((rec, i) => fn(rec, m[2], m[1], i)); return; }
  fn(doc, spec, "(top)", null);
}
function bagContains(bag, value) { return JSON.stringify(bag).indexOf(JSON.stringify(value)) !== -1; }

async function run() {
  console.log("=== V23 ROLLBACK REHEARSAL (artifact + saved-state schema) ===\n");
  fs.mkdirSync(ROLLDIR, { recursive: true });
  const results = {
    attribution_id: "attr-satmaps-v23-20260920-187", tool: "tools/v23_rollback_rehearsal.cjs",
    taken: new Date().toISOString(), release: null, candidate: null, restore: null, boot: null,
    schema: null, named_absences: [], failures: [], proofs: []
  };

  /* ---------------------------------------------------------------- 1. snapshot (the rollback target) */
  console.log("--- 1. SNAPSHOT: the release artifact and the prior-release record ---");
  const man = JSON.parse(fs.readFileSync(BUILD_MANIFEST, "utf8"));
  const art = fs.readFileSync(ARTIFACT);
  const artSha = sha(art);
  ok(artSha === man.output_sha256, "the release artifact matches its build manifest before the rehearsal (sha " +
    artSha.slice(0, 16) + "...)");
  fs.writeFileSync(PRIOR, art);
  ok(sha(fs.readFileSync(PRIOR)) === artSha,
    "the rollback target (design/release/rollback/desk_prior.html) is a byte-identical copy of the release artifact (" +
    art.length + " B)");

  const fixtureShas = {};
  ["saved_state_v1.json", "saved_state_v2.json", "saved_state_v3.json", "saved_state_future_v99.json",
    "saved_state_v3_captured.json"].forEach((f) => {
    const p = path.join(FIXDIR, f);
    fixtureShas[f] = fs.existsSync(p) ? { bytes: fs.statSync(p).size, sha256: sha(fs.readFileSync(p)) } : null;
  });
  const codeRevision = {};
  ["design/prototype/rts_game.html", "design/prototype/rts_game.js", "design/prototype/rts_app.css",
    "design/prototype/rts_guru.js"].forEach((rel) => {
    const p = path.join(SATMAPS, rel);
    codeRevision[rel] = fs.existsSync(p) ? sha(fs.readFileSync(p)) : null;
  });
  const prior = {
    taken: results.taken,
    artifact: { path: "design/build/desk.html", bytes: art.length, sha256: artSha },
    build_manifest: { path: "design/build/manifest.json", sha256: sha(fs.readFileSync(BUILD_MANIFEST)),
      output_sha256: man.output_sha256, assets: man.assets.length },
    saved_state: { schema_id: M.SCHEMA_ID, current_version: M.CURRENT_VERSION, fixtures: fixtureShas },
    code_revision: codeRevision,
    note: "V23 is the first release closure: the repo keeps no earlier release artifact (design/build/replay " +
      "holds DATA snapshots only), so the rollback target is the artifact snapshot taken at the start of this " +
      "rehearsal. The rehearsal proves the rollback mechanism (swap, drift detection, sha-verified restore, " +
      "offline boot) and the saved-state schema rollback - it does not claim a historical release was restored."
  };
  fs.writeFileSync(PRIOR_JSON, JSON.stringify(prior, null, 1) + "\n", "utf8");
  results.release = prior;
  ok(fs.existsSync(PRIOR_JSON), "the prior-release record is written (design/release/rollback/release_prior.json)");

  /* ---------------------------------------------------------------- 2. cutover + 3. rollback */
  console.log("\n--- 2. CUTOVER (drifted candidate) + 3. ROLLBACK (restore the prior artifact) ---");
  const candidate = Buffer.concat([art, Buffer.from(MARKER, "utf8")]);
  let restored = false;
  try {
    fs.writeFileSync(ARTIFACT, candidate);
    const candSha = sha(fs.readFileSync(ARTIFACT));
    results.candidate = { bytes: candidate.length, sha256: candSha, marker: MARKER.trim() };
    ok(candSha !== man.output_sha256, "the release gate REFUSES the drifted candidate: candidate sha " +
      candSha.slice(0, 16) + "... != manifest " + man.output_sha256.slice(0, 16) + "...");
    ok(candidate.length === art.length + Buffer.byteLength(MARKER),
      "the candidate differs from the release artifact only by the declared rehearsal marker (+" +
      Buffer.byteLength(MARKER) + " B)");
    fs.copyFileSync(PRIOR, ARTIFACT);
    restored = true;
    const backSha = sha(fs.readFileSync(ARTIFACT));
    results.restore = { bytes: fs.statSync(ARTIFACT).size, sha256: backSha, gate_passes: backSha === man.output_sha256 };
    ok(backSha === man.output_sha256 && fs.readFileSync(ARTIFACT).equals(art),
      "the rollback restores the prior artifact BYTE-FOR-BYTE and the release gate passes again (sha " +
      backSha.slice(0, 16) + "...)");
  } finally {
    if (!restored) fs.copyFileSync(PRIOR, ARTIFACT); /* never leave the release tree drifted */
    const finalSha = sha(fs.readFileSync(ARTIFACT));
    ok(finalSha === artSha, "the release artifact path is left exactly as found after the rehearsal (sha " +
      finalSha.slice(0, 16) + "...)");
  }

  /* ---------------------------------------------------------------- 4. boot the restored artifact offline */
  console.log("\n--- 4. OFFLINE BOOT OF THE RESTORED ARTIFACT ---");
  const { chromium } = require(path.join(NM, "playwright"));
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const net = [], errs = [];
  page.on("request", (r) => { if (!r.url().startsWith("file://")) net.push(r.url()); });
  page.on("pageerror", (e) => errs.push(e.message));
  const t0 = Date.now();
  await page.goto("file:///" + ARTIFACT.split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const bootMs = Date.now() - t0;
  const ready = await page.evaluate(() => document.body.getAttribute("data-ready"));
  await browser.close();
  results.boot = { ready: ready === "true", boot_ms: bootMs, network: net, page_errors: errs };
  ok(ready === "true", "the restored artifact boots offline with body[data-ready=true] (" + bootMs + " ms)");
  ok(net.length === 0, "the restored artifact makes NO network requests (" + net.length + ")");
  ok(errs.length === 0, "the restored artifact boots with no page errors (" + errs.length + ")");
  ok(sha(fs.readFileSync(ARTIFACT)) === artSha, "booting the restored artifact does not mutate it (sha unchanged)");

  /* ---------------------------------------------------------------- 5. saved-state schema rollback */
  console.log("\n--- 5. SAVED-STATE SCHEMA ROLLBACK (v3 -> v2 -> v3, no silent loss) ---");
  const fx = M.declaredFixtures();
  const realDoc = JSON.parse(fs.readFileSync(path.join(FIXDIR, "saved_state_v3_captured.json"), "utf8"));
  fs.writeFileSync(path.join(ROLLDIR, "saved_state_at_release_v3.json"), JSON.stringify(fx.v3, null, 1) + "\n", "utf8");
  ok(M.validate(fx.v3, 3).length === 0, "the saved-state document at release validates as v" + M.CURRENT_VERSION);
  const back = M.migrateBackward(fx.v3, 2);
  ok(back.ok && M.validate(back.doc, 2).length === 0, "the schema rollback v3 -> v2 completes and validates as v2");
  const bag32 = (back.doc._legacy || {})["3->2"] || {};
  const lost = [];
  M.LOSSY_BACKWARD["3->2"].forEach((spec) => {
    let present = false;
    eachAt(fx.v3, spec, (rec, key) => { if (has(rec, key) && bagContains(bag32, rec[key])) present = true; });
    if (spec === "replay") present = !!bag32.replay;
    if (!present) lost.push(spec);
  });
  ok(lost.length === 0, "every field v2 cannot hold is parked VERBATIM in _legacy[\"3->2\"] (declared, not dropped): " +
    (lost.join(", ") || "all " + M.LOSSY_BACKWARD["3->2"].length + " declared fields preserved"));
  const fwd = M.migrateForward(back.doc);
  ok(fwd.ok && eq(strip(fwd.doc), strip(fx.v3)),
    "re-forwarding after the rollback returns the EXACT v3 document (round trip stable, no silent loss)");
  const bReal = M.migrateBackward(realDoc, 1);
  const fReal = M.migrateForward(bReal.doc);
  const lostReal = noLoss(strip(realDoc), strip(fReal.doc));
  ok(fReal.ok && lostReal.length === 0,
    "the same rollback + re-forward on the desk's CAPTURED record set loses NOTHING (" +
    (lostReal.slice(0, 4).join(", ") || "every captured field returns with its value") + ")");
  const r99 = M.migrateBackward(Object.assign({}, M.deepClone(fx.v3), { schema_version: 99 }), 1);
  ok(!r99.ok, "the schema rollback REFUSES an unknown version (fail closed): " + r99.reason);
  results.schema = {
    schema_id: M.SCHEMA_ID, from: 3, to: 2, back_ok: back.ok, lost: lost, round_trip_exact: fwd.ok && eq(strip(fwd.doc), strip(fx.v3)),
    captured_no_loss: lostReal.length === 0, refused_future: !r99.ok,
    fixture: "design/release/rollback/saved_state_at_release_v3.json"
  };

  /* ---------------------------------------------------------------- results */
  results.named_absences = [
    "[NA-R1] No earlier RELEASE artifact exists in the repo (V23 is the first release closure; design/build/replay holds data snapshots, not artifacts), so the rollback target is the rehearsal-time artifact snapshot - the mechanism is proven, not a historical release restore.",
    "[NA-R2] The candidate is the release artifact plus one declared rehearsal marker (no product code is edited anywhere by this rehearsal); the desk files belong to the V28 wiring child."
  ];
  results.pass = pass;
  results.fail = fail;
  results.failures = failures;
  results.proofs = proofs.slice();
  fs.writeFileSync(RESULTS, JSON.stringify(results, null, 1) + "\n", "utf8");
  console.log("\n=== V23 ROLLBACK REHEARSAL: " + pass + " PASSED, " + fail + " FAILED ===");
  console.log("prior-release record -> design/release/rollback/release_prior.json");
  console.log("results              -> design/release/rollback/v23_rollback_results.json");
  if (fail) { console.log("\nFAILED:"); failures.forEach((f) => console.log("  - " + f)); }
  return fail ? 1 : 0;
}

if (require.main === module) {
  run().then((code) => process.exit(code)).catch((e) => { console.error(e); process.exit(2); });
}
module.exports = { run };
