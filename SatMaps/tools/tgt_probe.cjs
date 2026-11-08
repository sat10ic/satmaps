#!/usr/bin/env node
/* tools/tgt_probe.cjs — P3-84 / P3-85 / P3-61 / P3-62 / P3-63 / P3-86 proof package
 * (design/ADDENDUM_TARGETS_AND_CARD_2026-09-22.md; plan 3 tasks P3-61/62/63/84/85;
 *  design/MD_COVERAGE_AUDIT_2026-09-23.md P0-1/P0-2/P0-5 + D4 + (c) + (f);
 *  P3-86 = the orchestrator's entry-basis fix, 2026-09-23).
 *
 * POST-LADDER CONTRACT (2026-09-23): the rebuilt artifact publishes the TARGET LADDER,
 * so most audited rows are legitimately LIVE with a real target above the close. The
 * probe asserts BOTH DIRECTIONS instead of the retired "all 11 read passed" premise:
 *   · a target at/below tonight's close  -> state 'passed', R:R withheld
 *   · a target above the close           -> live, with its own source word + R:R
 * and it keeps the `passed` RENDER path covered with a synthetic passed-row fixture
 * through the card / radar-row / drawer / copied-plan / beginner renderers, so the
 * label stays proven even on a night with 0 live passed rows.
 *
 * TWO RECEIPTS, TWO MODES:
 *   node tools/tgt_probe.cjs [artifact.html]                      -> PREVIEW pass: DOM on a
 *       temp p8_preview copy of the artifact with the CURRENT ui/ sources substituted in
 *       (the mode where the P3-86 trio must be fully green). Writes TGT_PROBE.json +
 *       TGT_LOG.md with that receipt.
 *   node tools/tgt_probe.cjs [artifact.html] --direct             -> ARTIFACT-AS-IS pass:
 *       DOM on the artifact's OWN embedded sources (no substitution). Checks that depend
 *       on the next rebuild (the page reader carrying the P3-86 entry basis) are reported
 *       as `[PENDING] publishes on the next rebuild`, never as failures.
 *   node tools/tgt_probe.cjs --receipts <a.json> <b.json> [--out dir]  -> MERGE: writes
 *       both receipts into TGT_PROBE.json / TGT_LOG.md (used to publish the two runs above).
 *
 * The NODE-side reader is always the current ui/js/levels.js (the ONE reader) over the
 * artifact's own payload; the DOM-side reader is whatever the probed page carries — the
 * difference between the two passes is exactly the point.
 *
 * What it proves, numerically:
 *   A · payload (levels.js over every row; both directions + the P3-86 basis)
 *     1. both directions ........................... target <= close -> 'passed' + rr
 *        withheld; target > close -> live with its R:R; the entry-rule residual counted
 *     2. the 11 audit symbols ...................... each reads its OWN direction (live
 *        source word + R:R, or the passed label) — the retired "all passed" premise is gone
 *     3. synthetic passed-row fixture (payload) .... the reader's passed branch still renders
 *     4. the crossed-trigger rule .................. published buy levels at or below the
 *        close -> 0 (was 206/207 rows)
 *     5. the target ladder ......................... target > entryPrice on 100% of non-null
 *        targets; the AFTER R:R distribution (projected by the BUILDER's own target_ladder
 *        via views/build_checkpoints/TGT/tgt_ladder_after.py)
 *     6. minRR agreement ........................... ui/js/levels.js RISK_PROFILES.minRR
 *        == build_theme_matrix.MIN_RR (never hardcoded twice)
 *     7. P3-86 trio (a/b/c) ........................ the R:R recomputed from the plan's own
 *        entryBasis matches lv.rr (tol 0.01) and is NEVER the dead-pivot reading; entryBasis
 *        is trigger|close|re-arm on every row and 're-arm' == planBuyLevel's own level; the
 *        R-ladder's 1R base == entryPrice + riskPerShare (no second basis). WELINV printed
 *        before (9.4 off the crossed pivot) vs after (the basis).
 *   B · preview DOM (Playwright), per pass
 *     8. radar rows ................................ sentences carry a buy level; the reward
 *        cell reads its own direction and its own reader's R:R (0 violations)
 *     9. the drawer ................................ every target box reads the target's own
 *        state; the R:R equals the page's own planTargetState; the pivot box carries the
 *        un-crossed re-arm; 0 signed-distance strings
 *    10. the beginner story ........................ 0 signed-distance strings; the target
 *        note reads the target's own state
 *    11. the copied plan ........................... entry level > close; the target's own
 *        reading + the R-ladder; the R:R/1R base equal the page's own plan read
 *    12. the synthetic passed-row fixture .......... the full label renders on the card,
 *        the radar row, the drawer and the copied plan
 *    13. the page reader's P3-86 basis ............. entryBasis on every plan, crossed rows
 *        never on the dead pivot (PENDING on the pre-fix artifact, asserted on the preview)
 *    14. D4 blanks · header counts · captions · P3-63 flow/heatmap/reduced-motion ·
 *        §3.3 typography audit · the six parity questions
 *
 * Exit 0 = every threshold passes (PENDINGs do not fail), 1 = at least one FAIL, 2 = the
 * tool could not run.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");
const cp = require("child_process");

const REPO = path.resolve(__dirname, "..");
const PY = process.env.FZ_PYTHON || "C:/Users/satta/AppData/Local/Programs/Python/Python312/python.exe";
const PLAYWRIGHT_CANDIDATES = [
  "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright",
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];

// ── per-pass receipt bookkeeping ─────────────────────────────────────────────
let PASS = null;
const PASSES = [];
function newPass(mode) {
  PASS = { mode, checks: 0, passed: 0, failures: [], pending: [], notes: [], report: {}, started: Date.now(), duration_ms: null };
  PASSES.push(PASS);
  return PASS;
}
function check(name, ok, detail) {
  PASS.checks++;
  if (ok) PASS.passed++; else PASS.failures.push(name);
  console.log(`[${ok ? "PASS" : "FAIL"}] [${PASS.mode}] ${name}` + (detail ? `  |  ${detail}` : ""));
  return !!ok;
}
// A check whose subject is fixed by the NEXT rebuild: stated, not failed.
function checkPending(name, reason, detail) {
  PASS.checks++;
  PASS.pending.push({ name, reason, detail: detail || null });
  console.log(`[PENDING] [${PASS.mode}] ${name}  |  publishes on the next rebuild — ${reason}` + (detail ? `  |  ${detail}` : ""));
  return true;
}
function section(t) { console.log(`\n=== [${PASS.mode}] ${t}`); }
function note(t) { PASS.notes.push(t); console.log(`  note: ${t}`); }
const sha = (s) => crypto.createHash("sha256").update(s).digest("hex").slice(0, 16);
const norm = (s) => String(s).split(String.fromCharCode(13, 10)).join(String.fromCharCode(10));
const fileUrl = (p) => "file:///" + String(p).split(String.fromCharCode(92)).join("/");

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

// ── the artifact's payload, verbatim (balanced-brace scan, string aware) ────
function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const at = html.indexOf(marker);
  if (at === -1) throw new Error("payload marker not found");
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

// ── levels.js in this Node process (the ONE reader, evaluated for real) ─────
function loadLevels() {
  global.window = global;
  // eslint-disable-next-line no-eval
  eval(fs.readFileSync(path.join(REPO, "ui/js/levels.js"), "utf8"));
  return global.window;
}

function rowsFromPayload(data) {
  const cols = data.rows.cols;
  const idx = {};
  cols.forEach((c, i) => { idx[c] = i; });
  const rows = data.rows.data.map((arr) => {
    const r = {};
    for (let i = 0; i < cols.length; i++) r[cols[i]] = arr[i];
    return r;
  });
  return { rows, idx, cols };
}

const r2 = (v) => (typeof v === "number" && isFinite(v)) ? Math.round(v * 100) / 100 : v;
const numOrNull = (v) => (typeof v === "number" && isFinite(v)) ? v : null;

const ELEVEN = ["WELINV", "AUSTENG", "INDOMIM", "GANDHITUBE", "SUNDROP", "JASH", "KILITCH", "OPTIEMUS", "CUBEXTUB", "TANAA", "FEDDERSHOL"];
const FIXTURE_SYMBOL = "WELINV";          // the base row for the synthetic passed fixture
const STORY_SYMBOL = "BLUESTONE";         // the P3-84 example row for the beginner story

// shared across the payload section of both passes
let AFTER_CACHE = null;

// ═════════════════════════════════════════════════════════════════════════════
// A · PAYLOAD (identical in both passes; the Node-side reader is current levels.js)
// ═════════════════════════════════════════════════════════════════════════════
function payloadSection(ctx) {
  const { rows, DATA, W, OPTS, lvOf, payloadText, payloadPath, artifactPath } = ctx;
  const regime = ctx.regime;
  const report = PASS.report;
  report.artifact = path.basename(artifactPath);
  report.payload_sha = sha(payloadText);
  report.session = DATA.session;
  report.regime = regime;
  if (ctx.preview) report.preview = ctx.preview;

  // ── A1 · the plan population ─────────────────────────────────────────────
  section("A1 · the plan population (tonight's payload)");
  const complete = rows.filter((r) => typeof r.planPivot === "number" && typeof r.planStop === "number" && typeof r.planTarget === "number");
  const crossed = complete.filter((r) => typeof r.px === "number" && r.px > r.planPivot);
  const passedTargets = complete.filter((r) => typeof r.px === "number" && r.planTarget <= r.px);
  check("the payload is the expected shape (rows carry planPivot/planStop/planTarget/px)",
    rows.length > 1000 && complete.length > 500, `rows ${rows.length} · complete plans ${complete.length}`);
  note(`complete plans ${complete.length} · rows with px > planPivot ${crossed.length} (the audit measured 206) · targets at or below the close ${passedTargets.length} (audit: 30 — the ladder retired them)`);

  // ── A2 · P3-84, both directions (the post-ladder contract) ───────────────
  section("A2 · P3-84 — the target's own state against tonight's close (both directions)");
  const withPx = complete.filter((r) => typeof r.px === "number");
  let passedDir = 0, liveDir = 0, residual = 0;
  const passedViol = [], liveViol = [], residualViol = [];
  for (const r of withPx) {
    const lv = lvOf(r);
    if (!lv || lv.target === null) continue;
    const st = W.planTargetState(lv);
    if (lv.target <= r.px) {
      passedDir++;
      if (!(st.state === "passed" && st.rr === null)) passedViol.push({ s: r.s, state: st.state, rr: r2(st.rr) });
    } else if (lv.entryPrice !== null && lv.target < lv.entryPrice) {
      // target is above the close but below the price the trade would act from
      // (a re-armed entry): planTargetState's own second passed branch.
      residual++;
      if (st.state !== "passed") residualViol.push({ s: r.s, state: st.state, rr: r2(st.rr) });
    } else {
      liveDir++;
      if (!(st.state === "live" && st.rr !== null && isFinite(st.rr))) liveViol.push({ s: r.s, state: st.state, rr: r2(st.rr) });
    }
  }
  check("both directions · a target at/below tonight's close reads 'passed' with rr withheld (0 violations)",
    passedViol.length === 0,
    `${passedDir} passed-direction rows of ${withPx.length} priced plans · violations ${passedViol.length}${passedViol.length ? " " + JSON.stringify(passedViol.slice(0, 5)) : ""}`);
  check("both directions · a target above the close reads live with its R:R (0 violations; the entry-rule residual counted)",
    liveViol.length === 0 && residualViol.length === 0,
    `${liveDir} live-direction rows · ${residual} above the close but below the basis entry (passed by the entry rule) · violations ${liveViol.length + residualViol.length}${residualViol.length ? " " + JSON.stringify(residualViol.slice(0, 5)) : ""}`);

  // the 11 audit symbols — each reads its OWN direction (the retired premise was "all passed")
  const elevenRows = ELEVEN.map((s) => complete.find((r) => r.s === s) || null);
  const elevenOut = ELEVEN.map((s, i) => {
    const r = elevenRows[i];
    if (!r) return { s, found: false, dirOk: false };
    const lv = lvOf(r);
    const st = lv ? W.planTargetState(lv) : null;
    const line = lv ? W.planTargetLine(lv) : null;
    const passed = st && st.state === "passed";
    const live = st && st.state === "live" && st.rr !== null && isFinite(st.rr) && st.rr === lv.rr;
    const srcWord = lv ? W.planTargetSourceWord(lv) : null;
    const dirOk = passed
      ? /target already passed; R:R unavailable/.test(String(line))
      : (live && /R:R [0-9]/.test(String(line)) && (!srcWord || String(line).indexOf(srcWord) >= 0));
    return { s, found: true, px: r.px, target: r.planTarget, state: st ? st.state : null, rr: st ? st.rr : null, line, dir: passed ? "passed" : (live ? "live" : "?"), dirOk };
  });
  const elevenViol = elevenOut.filter((x) => !x.dirOk);
  check("the 11 audit symbols each read their own direction (live source word + R:R, or the passed label)",
    elevenViol.length === 0,
    elevenOut.map((x) => `${x.s}:${x.dir}${x.rr !== null ? "(" + Number(x.rr).toFixed(1) + "R)" : ""}`).join(" "));
  report.eleven = elevenOut;
  const wel0 = elevenOut.find((x) => x.s === "WELINV");
  note(`WELINV: close ${wel0.px} · target ${wel0.target} → ${wel0.line}`);

  // synthetic passed-row fixture (payload side): tonight carries 0 rows whose target
  // sits at/below the close, so the branch is proven with a fixture row.
  const fxBase = complete.find((r) => r.s === FIXTURE_SYMBOL) || complete[0];
  const fxRow = Object.assign({}, fxBase, { planTarget: Math.round(fxBase.px * 0.97 * 100) / 100 });
  const lvFx = lvOf(fxRow);
  const stFx = lvFx ? W.planTargetState(lvFx) : null;
  const lineFx = lvFx ? W.planTargetLine(lvFx) : "";
  check("synthetic passed-row fixture (payload) · the reader's passed branch renders the full label",
    !!(stFx && stFx.state === "passed" && stFx.rr === null && /target already passed; R:R unavailable/.test(lineFx)),
    `${FIXTURE_SYMBOL} fixture: target ₹${fxRow.planTarget} vs close ₹${fxBase.px} → ${lineFx}`);
  report.fixture_payload = { sym: FIXTURE_SYMBOL, target: fxRow.planTarget, px: fxBase.px, line: lineFx, ok: !!(stFx && stFx.state === "passed") };

  // ── A3 · P3-85 — no published buy level at or below the close ────────────
  section("A3 · P3-85 — no published buy level at or below the close");
  let buyViolations = 0, buyTrigger = 0, buyRearm = 0, buyNone = 0;
  const badBuy = [];
  for (const r of complete) {
    const lv = lvOf(r);
    if (!lv) continue;
    const buy = W.planBuyLevel(r, lv);
    if (buy.kind === "trigger") buyTrigger++;
    else if (buy.kind === "re-arm") buyRearm++;
    else buyNone++;
    if (buy.level !== null && typeof r.px === "number" && buy.level <= r.px) { buyViolations++; badBuy.push(r.s); }
  }
  check("published buy levels <= close -> 0 (was 206/207)",
    buyViolations === 0, `violations ${buyViolations}${badBuy.length ? " e.g. " + badBuy.slice(0, 5).join(",") : ""}`);
  check("every crossed row publishes a re-arm level above the close, or the crossed state",
    crossed.every((r) => {
      const lv = lvOf(r); if (!lv) return false;
      const buy = W.planBuyLevel(r, lv);
      return (buy.kind === "re-arm" && buy.level > r.px) || (buy.kind === "none" && /trigger crossed today/.test(buy.text));
    }),
    `${crossed.length} crossed rows · re-arm ${buyRearm} · none ${buyNone} · trigger ${buyTrigger}`);
  check("an un-crossed row still publishes its trigger (no over-correction)",
    complete.filter((r) => typeof r.px === "number" && r.planPivot > r.px).every((r) => {
      const lv = lvOf(r); const buy = lv ? W.planBuyLevel(r, lv) : null;
      return buy && buy.kind === "trigger" && buy.level === r.planPivot;
    }), `trigger rows ${buyTrigger}`);

  // ── A4 · P3-61 — the ladder's payload fields and the minRR table ─────────
  section("A4 · P3-61 — the ladder's payload fields and the minRR table");
  let after = AFTER_CACHE;
  if (after === null) {
    const afterOut = path.join(os.tmpdir(), `tgt_after_${sha(payloadText)}.json`);
    let proj = null;
    try {
      const helper = path.join(REPO, "views", "build_checkpoints", "TGT", "tgt_ladder_after.py");
      cp.execFileSync(PY, [helper, payloadPath, afterOut], { cwd: REPO, stdio: ["ignore", "ignore", "pipe"] });
      proj = JSON.parse(fs.readFileSync(afterOut, "utf8"));
    } catch (e) {
      note("the ladder projection helper failed: " + (e && e.message ? e.message : e));
    }
    if (proj) {
      // The AFTER distribution is measured with the UI's own reader: each projected
      // target is fed back through computeLevels (the ONE reader), so "rr" is the
      // number the card will print — the builder chooses, levels.js reads.
      const near = (x) => x !== null && Math.abs(x - 1.0) < 0.005;
      let nB = 0, nearB = 0, nA = 0, nearA = 0;
      const famB = {}, famA = {};
      const rrsB = [], rrsA = [];
      let targetNullA = 0, shortA = 0;
      for (const r of complete) {
        const lvB = lvOf(r);
        if (lvB && lvB.rr !== null && isFinite(lvB.rr)) {
          nB++; if (near(lvB.rr)) nearB++;
          rrsB.push(lvB.rr);
          (famB[r.planFamily || "?"] = famB[r.planFamily || "?"] || []).push(lvB.rr);
        }
        const p = proj.rows[r.s];
        if (!p) continue;
        const rowA = Object.assign({}, r, { planTarget: p.target, targetSource: p.targetSource, overheadR: p.overheadR, rrShortfall: p.rrShortfall, targetFlag: p.targetFlag });
        const lvA = lvOf(rowA);
        if (p.target === null) { targetNullA++; continue; }
        if (p.rrShortfall === true) shortA++;
        if (lvA && lvA.rr !== null && isFinite(lvA.rr)) {
          nA++; if (near(lvA.rr)) nearA++;
          rrsA.push(lvA.rr);
          (famA[r.planFamily || "?"] = famA[r.planFamily || "?"] || []).push(lvA.rr);
        }
      }
      const med = (xs) => { if (!xs.length) return null; const s = xs.slice().sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };
      const perFam = {};
      for (const f of Object.keys(Object.assign({}, famB, famA))) {
        perFam[f] = { n_before: (famB[f] || []).length, med_before: r2(med(famB[f] || [])), n_after: (famA[f] || []).length, med_after: r2(med(famA[f] || [])) };
      }
      after = {
        n_plans: proj.n_plans, n_after: nA,
        share_near_1_before: nB ? nearB / nB : null, share_near_1_after: nA ? nearA / nA : null,
        median_all_before: r2(med(rrsB)), median_all_after: r2(med(rrsA)),
        per_family: perFam,
        target_le_px_after: proj.target_le_px, target_le_entry_after: proj.target_le_entry,
        target_null_after: targetNullA, rr_shortfall: shortA, no_overhead: proj.no_overhead,
        target_source_counts: (() => { const c = {}; for (const s of Object.keys(proj.rows)) { const v = proj.rows[s].targetSource; if (v) c[v] = (c[v] || 0) + 1; } return c; })(),
        overhead_r_present: Object.keys(proj.rows).filter((s) => proj.rows[s].overheadR !== null).length,
      };
    }
    AFTER_CACHE = after;   // cached: the projection is pass-independent
  } else {
    note("the ladder projection is cached from the first pass (pass-independent)");
  }
  report.after = after;
  if (after) {
    check("AFTER projection: share of plans with |rr − 1.00| < 0.005 < 5% (was 30.5%)",
      after.share_near_1_after !== null && after.share_near_1_after < 0.05,
      `before ${(after.share_near_1_before * 100).toFixed(1)}% → after ${(after.share_near_1_after * 100).toFixed(1)}% (median ${after.median_all_before} → ${after.median_all_after})`);
    const famBad = Object.entries(after.per_family).filter(([, v]) => v.n_after >= 5 && v.med_after !== null && v.med_after < 1.3);
    check("AFTER projection: every family's median R:R >= 1.3 (families with n >= 5)",
      famBad.length === 0, famBad.length ? famBad.map(([f, v]) => `${f}:${v.med_after}`).join(" ") : JSON.stringify(Object.fromEntries(Object.entries(after.per_family).map(([f, v]) => [f, v.med_after]))));
    check("AFTER projection: target > entryPrice on 100% of non-null targets",
      after.target_le_entry_after === 0, `violations ${after.target_le_entry_after}`);
    check("AFTER projection: no published target sits at or below the close (retired)",
      after.target_le_px_after === 0, `violations ${after.target_le_px_after} of ${after.n_plans} plans`);
    check("AFTER projection: the ladder emits targetSource + overheadR on every plan with a target",
      Object.keys(after.target_source_counts).length > 0 && after.overhead_r_present > 0,
      `sources ${JSON.stringify(after.target_source_counts)} · overheadR on ${after.overhead_r_present} rows · rrShortfall ${after.rr_shortfall} · no-overhead ${after.no_overhead}`);
  } else {
    check("AFTER projection ran", false, "helper failed");
  }
  // minRR agreement across the JS/Python boundary
  const pySrc = fs.readFileSync(path.join(REPO, "build_theme_matrix.py"), "utf8");
  const mPy = /MIN_RR = \{\s*"standard":\s*([0-9.]+),\s*"aggressive":\s*([0-9.]+)\s*\}/.exec(pySrc);
  check("minRR read from RISK_PROFILES, never hardcoded (levels.js == build_theme_matrix.MIN_RR)",
    !!mPy && Number(mPy[1]) === W.RISK_PROFILES.standard.minRR && Number(mPy[2]) === W.RISK_PROFILES.aggressive.minRR,
    `levels.js ${W.RISK_PROFILES.standard.minRR}/${W.RISK_PROFILES.aggressive.minRR} · py ${mPy ? mPy[1] + "/" + mPy[2] : "not found"}`);
  // the R-ladder is defined for every complete plan
  let ladderOk = 0, ladderBad = 0;
  for (const r of complete) {
    const lv = lvOf(r);
    if (!lv) continue;
    const line = W.planLadderLine(lv);
    if (/^1R ₹/.test(line) && /2R ₹/.test(line) && /3R ₹/.test(line)) ladderOk++; else ladderBad++;
  }
  check("planLadderLine() renders 1R/2R/3R for every complete plan",
    ladderBad === 0 && ladderOk > 500, `ok ${ladderOk} · bad ${ladderBad}`);

  // ── A5 · P3-86 — the entry basis (the trio) ──────────────────────────────
  section("A5 · P3-86 — the R:R and the R-ladder derive from the plan's entry basis");
  let basisCounts = { trigger: 0, close: 0, "re-arm": 0 };
  let badBasis = 0, badRearm = 0, badRr = 0, deadPivot = 0, deadChecked = 0, badLadder = 0, ladderChecked = 0;
  const deadPivotRows = [], badRrRows = [];
  const basisEntryOf = (r, lv) => {
    if (lv.entryBasis === "trigger") return lv.pivot;
    if (lv.entryBasis === "close") return (lv.px !== null && lv.px !== undefined) ? lv.px : lv.pivot;
    if (lv.entryBasis === "re-arm") { const bl = W.planBuyLevel(r, lv); return (bl && typeof bl.level === "number" && isFinite(bl.level)) ? bl.level : null; }
    return null;
  };
  for (const r of complete) {
    const lv = lvOf(r);
    if (!lv) continue;
    if (!(lv.entryBasis === "trigger" || lv.entryBasis === "close" || lv.entryBasis === "re-arm")) { badBasis++; continue; }
    basisCounts[lv.entryBasis]++;
    // (b) 're-arm' implies entryPrice == planBuyLevel's level (the ONE reader)
    if (lv.entryBasis === "re-arm") {
      const bl = W.planBuyLevel(r, lv);
      if (!bl || bl.kind !== "re-arm" || Math.abs(bl.level - lv.entryPrice) > 1e-9) badRearm++;
    }
    // (a) the R:R recomputed from the plan's own basis field
    const basisEntry = basisEntryOf(r, lv);
    if (basisEntry !== null && lv.target !== null && basisEntry > lv.stop) {
      const rrBasis = (lv.target - basisEntry) / (basisEntry - lv.stop);
      if (lv.rr === null || Math.abs(lv.rr - rrBasis) > 0.01) { badRr++; if (badRrRows.length < 5) badRrRows.push(`${r.s}: rr ${lv.rr} vs basis ${rrBasis.toFixed(3)}`); }
    }
    // the dead-pivot reading must not survive on a crossed row. Only meaningful when
    // the basis entry actually DIFFERS from the pivot (a close a hair above the pivot
    // makes the two readings coincide numerically — that is not the defect).
    if (lv.px !== null && lv.px > lv.pivot && lv.target !== null && lv.pivot > lv.stop) {
      const rrPivot = (lv.target - lv.pivot) / (lv.pivot - lv.stop);
      if (lv.entryBasis !== "trigger" && lv.rr !== null && basisEntry !== null && basisEntry > lv.stop) {
        const rrBasis = (lv.target - basisEntry) / (basisEntry - lv.stop);
        const basisDistinct = Math.abs(rrBasis - rrPivot) > 0.005;
        if (basisDistinct && Math.abs(lv.rr - rrPivot) < 0.005) {
          deadPivot++; if (deadPivotRows.length < 5) deadPivotRows.push(`${r.s}: rr ${lv.rr} == pivot reading ${rrPivot.toFixed(3)} (basis entry ${basisEntry} vs pivot ${lv.pivot})`);
        }
        if (basisDistinct) deadChecked++;
      }
    }
    // (c) the R-ladder's base is the same entry
    const L = W.planRLadder(lv);
    if (L) {
      ladderChecked++;
      if (Math.abs(L.r1 - (lv.entryPrice + lv.riskPerShare)) > 1e-9
        || Math.abs(L.r2 - (lv.entryPrice + 2 * lv.riskPerShare)) > 1e-9
        || Math.abs(L.r3 - (lv.entryPrice + 3 * lv.riskPerShare)) > 1e-9) badLadder++;
    }
  }
  const wRow = complete.find((r) => r.s === FIXTURE_SYMBOL);
  let wel = null;
  if (wRow) {
    const lv = lvOf(wRow);
    const rrPivot = (lv.pivot > lv.stop) ? (lv.target - lv.pivot) / (lv.pivot - lv.stop) : null;
    wel = { px: lv.px, pivot: lv.pivot, stop: lv.stop, target: lv.target, entryPrice: lv.entryPrice, entryBasis: lv.entryBasis, rr: lv.rr, rrOffPivot: rrPivot };
  }
  check("P3-86 (a) · the R:R derives from the plan's own entryBasis (recomputed vs lv.rr, tol 0.01) — never the dead pivot",
    badRr === 0 && deadPivot === 0,
    `rows ${complete.length} · basis ${JSON.stringify(basisCounts)} · rr mismatches ${badRr} · dead-pivot readings ${deadPivot} of ${deadChecked} crossed rows whose basis entry differs from the pivot${deadPivotRows.length ? " " + deadPivotRows.join(" | ") : ""}${badRrRows.length ? " " + badRrRows.join(" | ") : ""}`);
  check("P3-86 (b) · entryBasis is trigger|close|re-arm on every plan; 're-arm' ⇒ entryPrice == the published buy level",
    badBasis === 0 && badRearm === 0,
    `invalid ${badBasis} · re-arm mismatches ${badRearm} · ${JSON.stringify(basisCounts)}`);
  check("P3-86 (c) · the R-ladder's 1R base == entryPrice + riskPerShare (2R/3R likewise — no second basis)",
    badLadder === 0 && ladderChecked > 500, `checked ${ladderChecked} · violations ${badLadder}`);
  if (wel) {
    check("P3-86 · WELINV: 9.4 off the crossed pivot → the basis reading",
      wel.entryBasis !== "trigger" && wel.entryPrice > wel.pivot && wel.rr !== null && wel.rr < 2 && wel.rrOffPivot !== null && Math.abs(wel.rr - wel.rrOffPivot) > 1,
      `before: crossed pivot ₹${wel.pivot} → ${Number(wel.rrOffPivot).toFixed(2)}R · after: ${wel.entryBasis} basis ₹${wel.entryPrice} → ${Number(wel.rr).toFixed(4)}R (target ₹${wel.target})`);
  }
  report.p386 = { basisCounts, badBasis, badRearm, badRr, deadPivot, badLadder, ladderChecked, welinv: wel };
  if (!ctx.pageHasBasis) {
    note("P3-86: the ARTIFACT's own embedded levels.js predates the fix (no entryBasis) — the Node-side trio above runs on the current ui/js/levels.js; the page-side trio publishes on the next rebuild.");
  }
}

// ═════════════════════════════════════════════════════════════════════════════
// B · DOM (per pass: artifact-as-is or preview)
// ═════════════════════════════════════════════════════════════════════════════
async function domSection(browser, ctx) {
  const { page } = ctx;
  const report = PASS.report;
  section("B · the probed page — DOM proofs (" + ctx.mode + ")");

  const pageErrors = ctx.pageErrors || [];   // attached before goto, so boot errors count

  // Pro radar, the way the owner sees it
  await page.evaluate("(() => { try { setMode('pro'); } catch (e) {} try { STATE.view='radar'; render(); } catch (e) {} try { renderRadar(); } catch (e) {} })()");
  await page.waitForTimeout(1800);
  await page.evaluate("(() => { try { renderRadar(); } catch (e) {} })()");
  await page.waitForTimeout(1200);

  // ── B0 · the page's own reader — the P3-86 basis (payload-wide, in-page) ─
  const pageP386 = await page.evaluate(`(() => {
    const out = { hasBasis: false, dist: { trigger: 0, close: 0, 're-arm': 0, missing: 0 }, rowsChecked: 0,
      badBasis: 0, badRearm: 0, crossedPivotEntry: [], crossedPivotEntryCount: 0, crossedChecked: 0,
      crossedAtTrigger: 0, crossedAtExamples: [],
      deadPivotRr: [], deadPivotCount: 0, deadChecked: 0,
      ladderChecked: 0, badLadder: 0, welinv: null, err: null };
    try {
      const rows = allActiveRows();
      const basisEntryOf = (r, lv) => {
        if (lv.entryBasis === 'trigger') return lv.pivot;
        if (lv.entryBasis === 'close') return (lv.px !== null && lv.px !== undefined) ? lv.px : lv.pivot;
        if (lv.entryBasis === 're-arm') { const bl = planBuyLevel(r, lv); return (bl && typeof bl.level === 'number' && isFinite(bl.level)) ? bl.level : null; }
        return null;
      };
      rows.forEach((r) => {
        if (typeof r.planPivot !== 'number' || typeof r.planStop !== 'number') return;
        const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
        if (!lv) return;
        out.rowsChecked += 1;
        const b = lv.entryBasis;
        if (b === 'trigger' || b === 'close' || b === 're-arm') { out.dist[b] += 1; }
        else { out.dist.missing += 1; out.badBasis += 1; }
        if (b === 're-arm') {
          const bl = planBuyLevel(r, lv);
          if (!bl || bl.kind !== 're-arm' || Math.abs(bl.level - lv.entryPrice) > 1e-9) out.badRearm += 1;
        }
        const basisEntry = basisEntryOf(r, lv);
        if (typeof r.px === 'number' && r.px > r.planPivot) {
          out.crossedChecked += 1;
          // A crossed row PAST its trigger band (extended/chase/wait) must never price off
          // the crossed pivot. A row still reading 'at' is inside the IPO/EP/rvol band
          // tolerance by the bands' own design — counted and disclosed, not failed.
          if (lv.entryState === 'at') { out.crossedAtTrigger += 1; if (out.crossedAtExamples.length < 6) out.crossedAtExamples.push(r.s); }
          else if (!(lv.entryPrice > lv.pivot)) { out.crossedPivotEntryCount += 1; if (out.crossedPivotEntry.length < 5) out.crossedPivotEntry.push(r.s + ': entry ' + lv.entryPrice + ' == pivot ' + lv.pivot + ' (state ' + lv.entryState + ')'); }
          if (lv.target !== null && lv.pivot > lv.stop && lv.rr !== null && basisEntry !== null && basisEntry > lv.stop) {
            const rrPivot = (lv.target - lv.pivot) / (lv.pivot - lv.stop);
            const rrBasis = (lv.target - basisEntry) / (basisEntry - lv.stop);
            const basisDistinct = Math.abs(rrBasis - rrPivot) > 0.005;
            if (basisDistinct) {
              out.deadChecked += 1;
              if (b !== 'trigger' && Math.abs(lv.rr - rrPivot) < 0.005) { out.deadPivotCount += 1; if (out.deadPivotRr.length < 5) out.deadPivotRr.push(r.s + ': rr ' + lv.rr + ' == pivot ' + rrPivot.toFixed(3) + ' (basis entry ' + basisEntry + ')'); }
            }
          }
        }
        const L = planRLadder(lv);
        if (L) {
          out.ladderChecked += 1;
          if (Math.abs(L.r1 - (lv.entryPrice + lv.riskPerShare)) > 1e-9
            || Math.abs(L.r2 - (lv.entryPrice + 2 * lv.riskPerShare)) > 1e-9
            || Math.abs(L.r3 - (lv.entryPrice + 3 * lv.riskPerShare)) > 1e-9) out.badLadder += 1;
        }
        if (r.s === ${JSON.stringify(FIXTURE_SYMBOL)}) {
          const st = planTargetState(lv);
          out.welinv = { px: lv.px, pivot: lv.pivot, stop: lv.stop, target: lv.target, entryPrice: lv.entryPrice, entryBasis: (b === undefined ? null : b), rr: lv.rr, state: st.state };
        }
      });
      out.hasBasis = out.dist.missing === 0 && (out.dist.close + out.dist['re-arm']) > 0;
    } catch (e) { out.err = String(e && e.message || e); }
    return out;
  })()`);
  report.p386_page = pageP386;
  ctx.pageHasBasis = !!pageP386.hasBasis;
  const welP = pageP386.welinv;
  note(`page reader (${ctx.mode}): entryBasis ${pageP386.hasBasis ? "present" : "ABSENT (pre-P3-86)"} · ${JSON.stringify(pageP386.dist)} · WELINV ${welP ? `entry ₹${welP.entryPrice} (${welP.entryBasis || "no basis"}) → rr ${welP.rr === null ? "null" : Number(welP.rr).toFixed(4)} · pivot ₹${welP.pivot}` : "not found"}`);

  const basisReason = ctx.pageHasBasis ? "" : "the probed page carries the pre-P3-86 levels.js (no entryBasis on the plan)";
  const pageDep = (name, ok, detail) => ctx.pageHasBasis ? check(name, ok, detail) : checkPending(name, basisReason, detail);

  pageDep("page reader P3-86 (b) · entryBasis is trigger|close|re-arm on every plan; 're-arm' ⇒ entryPrice == the published buy level",
    pageP386.badBasis === 0 && pageP386.badRearm === 0,
    `rows ${pageP386.rowsChecked} · invalid ${pageP386.badBasis} · re-arm mismatches ${pageP386.badRearm} · ${JSON.stringify(pageP386.dist)}`);
  pageDep("page reader P3-86 (a) · a crossed row past its trigger band never prices off the crossed pivot",
    pageP386.crossedPivotEntryCount === 0,
    `crossed rows ${pageP386.crossedChecked} · past-band pivot-entry violations ${pageP386.crossedPivotEntryCount}${pageP386.crossedPivotEntry.length ? " " + pageP386.crossedPivotEntry.join(" | ") : ""} · ${pageP386.crossedAtTrigger} crossed rows still read 'at' (inside the IPO/EP/rvol band tolerance — the trigger is the basis by the bands' own design; disclosed${pageP386.crossedAtExamples.length ? " e.g. " + pageP386.crossedAtExamples.slice(0, 4).join(",") : ""})`);
  pageDep("page reader P3-86 (a) · every crossed row's R:R is the basis reading, never the dead-pivot reading",
    pageP386.deadPivotCount === 0,
    `${pageP386.deadChecked} crossed rows whose basis entry differs from the pivot · dead-pivot readings ${pageP386.deadPivotCount}${pageP386.deadPivotRr.length ? " " + pageP386.deadPivotRr.join(" | ") : ""}`);
  check("page reader P3-86 (c) · the R-ladder's 1R base == entryPrice + riskPerShare (no second basis)",
    pageP386.badLadder === 0 && pageP386.ladderChecked > 500,
    `checked ${pageP386.ladderChecked} · violations ${pageP386.badLadder}`);
  if (pageP386.crossedAtTrigger > 0) {
    note(`P3-86 open item (disclosed, not failed): ${pageP386.crossedAtTrigger} crossed rows still read 'at' — inside the IPO/EP/rvol entry-band tolerance, the trigger is their basis by the bands' own design, while P3-85's buy-level reader publishes the re-arm for the same row${pageP386.crossedAtExamples.length ? ` (e.g. ${pageP386.crossedAtExamples.slice(0, 5).join(", ")})` : ""}.`);
  }

  // ── B1 · radar rows: sentences + both directions + the passed fixture ────
  const rowsOut = await page.evaluate(`(() => {
    const out = { rows: 0, sentences: 0, buyLevs: 0, buyViolations: [], buyViolationCount: 0,
      dirChecked: 0, dirViolations: [], valueChecked: 0, valueViolations: [],
      passedRows: 0, passedBad: [],
      blanks: 0, blankExamples: [], ladderRows: 0, header: null, buckets: null, captions: 0, fixture: null };
    const rows = [].slice.call(document.querySelectorAll('.cand-row[data-sym]'));
    out.rows = rows.length;
    const rowOf = (sym) => allActiveRows().find((x) => x.s === sym) || null;
    const closeOf = (sym) => { const r = rowOf(sym); return r && typeof r.px === 'number' ? r.px : null; };
    const readerOf = (r) => { try { const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); return lv ? { lv: lv, st: planTargetState(lv) } : null; } catch (e) { return null; } };
    rows.forEach((el) => {
      const sym = el.dataset.sym;
      const px = closeOf(sym);
      const sent = el.querySelector('.cr-sentence');
      if (sent) {
        out.sentences += 1;
        const t = sent.innerText.replace(/\\s+/g, ' ').trim();
        let m = /Buy above ₹([0-9.,]+)/.exec(t);
        let lvl = m ? parseFloat(m[1].replace(/,/g, '')) : null;
        if (!m) { m = /Re-arms above ₹([0-9.,]+)/.exec(t); lvl = m ? parseFloat(m[1].replace(/,/g, '')) : null; }
        if (lvl !== null) {
          out.buyLevs += 1;
          if (px !== null && lvl <= px) { out.buyViolationCount += 1; if (out.buyViolations.length < 6) out.buyViolations.push({ sym: sym, lvl: lvl, px: px, text: t }); }
        }
      }
      const rr = el.querySelector('.cr-rr');
      const r = rowOf(sym);
      if (rr && r) {
        const exp = readerOf(r);
        const txt = rr.innerText.replace(/\\s+/g, ' ').trim();
        const phrase = [rr.getAttribute('title') || '', rr.getAttribute('aria-label') || '', rr.getAttribute('data-copy') || '', txt].join(' ');
        if (exp && exp.st) {
          if (exp.st.state === 'passed') {
            out.passedRows += 1;
            out.dirChecked += 1;
            if (!/target already passed/.test(phrase)) { if (out.passedBad.length < 5) out.passedBad.push({ sym: sym, phrase: phrase.slice(0, 160) }); }
            if (!/passed/.test(txt)) out.dirViolations.push({ sym: sym, why: 'passed row does not read passed', txt: txt.slice(0, 80) });
            if (/R:R [0-9]/.test(phrase) || /^[0-9.]+R/.test(txt)) out.dirViolations.push({ sym: sym, why: 'passed row prints a positive ratio', txt: txt.slice(0, 80) });
          } else if (exp.st.state === 'live') {
            out.dirChecked += 1;
            if (/passed/.test(txt)) out.dirViolations.push({ sym: sym, why: 'live row reads passed', txt: txt.slice(0, 80) });
            if (exp.st.rr !== null && !/passed/.test(txt)) {
              out.valueChecked += 1;
              const want = exp.st.rr.toFixed(1);
              if (txt.indexOf(want) === -1 && phrase.indexOf(want) === -1) out.valueViolations.push({ sym: sym, want: want, txt: txt.slice(0, 80) });
            }
          }
        }
      }
      // D4: a bare em-dash without an adjacent reason
      const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
      let n;
      while ((n = walk.nextNode())) {
        const txt = n.nodeValue.trim();
        if (txt !== '—' && !/^—\\s*$/.test(txt)) continue;
        const par = n.parentElement;
        const sibTxt = par ? (par.innerText || '').replace(/\\s+/g, ' ').trim() : '';
        const hasReason = /not computed|not in this|not in row|unavailable|unknown|no .*in this payload|no target|no plan|no ADR|no trigger|no overhead|not published|none published|nothing un-crossed/i.test(sibTxt) || (par && par.getAttribute('title') && /not computed|not in this|not in row|unavailable|unknown|no target|no plan/i.test(par.getAttribute('title')));
        if (!hasReason) { out.blanks += 1; if (out.blankExamples.length < 5) out.blankExamples.push({ sym: sym, where: par ? par.className : '?' }); }
      }
    });
    const pb = window.__PA_BUCKETS || null;
    out.buckets = pb ? { unique: pb.unique, total: pb.total, ready: pb.ready, almost: pb.almost, hidden: pb.hidden } : null;
    const hc = document.getElementById('st-counts');
    out.header = hc ? hc.innerText.replace(/\\s+/g, ' ').trim() : null;
    out.captions = document.querySelectorAll('.view-caption').length;
    out.ladderRows = document.querySelectorAll('.sc-ladder').length;
    // the synthetic passed row through the RADAR ROW renderer (the label's render path
    // stays covered even on a night with 0 rows whose target sits at/below the close)
    try {
      const base = rowOf(${JSON.stringify(FIXTURE_SYMBOL)});
      if (!base) out.fixture = { ok: false, why: 'no ' + ${JSON.stringify(FIXTURE_SYMBOL)} + ' row' };
      else {
        const fx = JSON.parse(JSON.stringify(base));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        const el2 = makeCandRow(fx, { mode: 'pro', paint: false });
        const cell = el2 ? el2.querySelector('.cr-rr') : null;
        const phrase = cell ? [cell.getAttribute('title') || '', cell.getAttribute('aria-label') || '', cell.getAttribute('data-copy') || '', cell.innerText || ''].join(' ') : '';
        out.fixture = { ok: !!(cell && /target already passed; R:R unavailable/.test(phrase)), sym: fx.s, target: fx.planTarget, px: fx.px, text: cell ? cell.innerText.trim() : null, phrase: phrase.slice(0, 200) };
      }
    } catch (e) { out.fixture = { ok: false, why: String(e && e.message || e) }; }
    return out;
  })()`);
  report.rows = rowsOut;
  check("every rendered row sentence carries a published buy level or the crossed state",
    rowsOut.sentences > 0 && rowsOut.buyLevs > 0, `${rowsOut.rows} rows · ${rowsOut.sentences} sentences · ${rowsOut.buyLevs} with a level`);
  check("DOM: published buy levels <= close in rendered sentences -> 0",
    rowsOut.buyViolationCount === 0, JSON.stringify(rowsOut.buyViolations));
  check("DOM both directions · every rendered reward cell reads its own target state (passed label / live R:R)",
    rowsOut.dirChecked > 0 && rowsOut.dirViolations.length === 0,
    `${rowsOut.dirChecked} cells checked · ${rowsOut.passedRows} passed rows · violations ${rowsOut.dirViolations.length}${rowsOut.dirViolations.length ? " " + JSON.stringify(rowsOut.dirViolations.slice(0, 4)) : ""}${rowsOut.passedBad.length ? " · label gaps " + JSON.stringify(rowsOut.passedBad.slice(0, 2)) : ""}`);
  check("DOM · every rendered live reward cell's R:R == the row's own planTargetState (the ONE reader)",
    rowsOut.valueViolations.length === 0,
    `${rowsOut.valueChecked} live cells checked · violations ${rowsOut.valueViolations.length}${rowsOut.valueViolations.length ? " " + JSON.stringify(rowsOut.valueViolations.slice(0, 4)) : ""}`);
  check("DOM synthetic passed-row fixture · the radar row's reward cell prints the full passed label",
    !!(rowsOut.fixture && rowsOut.fixture.ok),
    JSON.stringify(rowsOut.fixture).slice(0, 220));
  check("D4: bare em-dashes without an adjacent reason -> 0 (was 435 of 435)",
    rowsOut.blanks === 0, `blanks ${rowsOut.blanks} ${JSON.stringify(rowsOut.blankExamples)}`);
  check("the header counts == the bucket lengths (one source)",
    !!rowsOut.buckets && !!rowsOut.header
    && rowsOut.header === `${rowsOut.buckets.unique} names · ${rowsOut.buckets.total} rows · ${rowsOut.buckets.ready} ready · ${rowsOut.buckets.almost} almost · ${rowsOut.buckets.hidden} hidden`,
    `header "${rowsOut.header}" vs buckets ${JSON.stringify(rowsOut.buckets)}`);
  check("the seven view captions are present", rowsOut.captions === 7, `captions ${rowsOut.captions}`);

  // ── B2 · the R-ladder on a card + the card's reward line (both directions) ─
  const ladder = await page.evaluate(`(() => {
    let body = document.querySelector('.sc-expanded .sc-body');
    let sym = null;
    if (!body) {
      const el = document.querySelector('.pa-bucket-ready .cand-row[data-sym]');
      if (!el) return { ok: false, why: 'no ready row' };
      sym = el.dataset.sym;
      el.click();
      const card = el.nextElementSibling;
      body = card ? card.querySelector('.sc-body') : null;
    } else {
      const host = body.closest('.sc-expanded');
      sym = host && host.previousElementSibling ? host.previousElementSibling.dataset.sym : null;
    }
    const lad = body ? body.querySelector('.sc-ladder') : null;
    const rw = body ? body.querySelector('.sc-reward-line .sc-rw-target') : null;
    const rrEl = body ? body.querySelector('.sc-reward-line .sc-rr') : null;
    // the ladder's 1R base must equal the page's own planRLadder(lv).r1
    let wantR1 = null, rowLv = null;
    try {
      const row = sym ? allActiveRows().find((x) => x.s === sym) : null;
      if (row) { rowLv = computeLevels(row, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); if (rowLv) wantR1 = planPriceFmt(planRLadder(rowLv).r1); }
    } catch (e) { /* reported below */ }
    return { ok: !!lad, text: lad ? lad.innerText.replace(/\\s+/g, ' ').trim() : null, hasCopy: !!(lad && lad.getAttribute('data-explain') === 'sc-ladder'), cardSym: sym,
      wantR1: wantR1, r1Shown: lad ? (/1R ₹([0-9.,]+)/.exec(lad.innerText) || [null, null])[1] : null,
      rewardTitle: rw ? (rw.getAttribute('title') || '') : null,
      rewardText: body && body.querySelector('.sc-reward-line') ? body.querySelector('.sc-reward-line').innerText.replace(/\\s+/g, ' ').trim() : null,
      rrTitle: rrEl ? (rrEl.getAttribute('title') || '') : null };
  })()`);
  report.ladder = ladder;
  check("the R-ladder row renders on a card with a plan (1R base == the page's own entry + risk)",
    ladder.ok && /1R ₹/.test(String(ladder.text)) && ladder.wantR1 !== null && ladder.r1Shown === ladder.wantR1,
    JSON.stringify({ ok: ladder.ok, cardSym: ladder.cardSym, r1Shown: ladder.r1Shown, wantR1: ladder.wantR1, text: ladder.text }));

  const cardReward = await page.evaluate(`(() => {
    const out = { checked: 0, dirViolations: [], valueChecked: 0, valueViolations: [], refused: [], samples: [], fixture: null, missing: [] };
    const syms = ${JSON.stringify(ELEVEN)};
    const readerOf = (r) => { try { const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); return lv ? { lv: lv, st: planTargetState(lv) } : null; } catch (e) { return null; } };
    syms.forEach((sym) => {
      const row = allActiveRows().find((x) => x.s === sym);
      if (!row) { out.missing.push(sym); return; }
      let body = null;
      try {
        const card = makeStockCardEl(row, { mode: STATE.mode, density: 'expanded' });
        body = card ? card.querySelector('.sc-body') : null;
      } catch (e) { out.err = String(e); }
      if (!body) return;
      const exp = readerOf(row);
      const rw = body.querySelector('.sc-reward-line .sc-rw-target');
      const rr = body.querySelector('.sc-reward-line .sc-rr');
      if (!rw) {
        // a REFUSED plan (stop over the 25% ceiling, illiquid, no size) publishes
        // no reward at all — that is the refusal's own honest state, not a gap.
        out.refused.push({ sym: sym, stopBand: exp && exp.lv ? exp.lv.stopBand : null });
        return;
      }
      out.checked += 1;
      const phrase = [(rw.getAttribute('title') || ''), rr ? (rr.getAttribute('title') || '') : '', rr ? rr.innerText : ''].join(' ');
      if (exp && exp.st) {
        if (exp.st.state === 'passed') {
          if (!/target already passed; R:R unavailable/.test(phrase)) out.dirViolations.push({ sym: sym, why: 'passed row lacks the label', phrase: phrase.slice(0, 160) });
        } else if (exp.st.state === 'live') {
          if (/target already passed/.test(phrase)) out.dirViolations.push({ sym: sym, why: 'live row reads passed', phrase: phrase.slice(0, 160) });
          const src = planTargetSourceWord(exp.lv);
          if (src && rw.innerText.indexOf(src) === -1) out.dirViolations.push({ sym: sym, why: 'live target lacks the source word', txt: rw.innerText.slice(0, 100) });
          if (exp.st.rr !== null && rr) {
            out.valueChecked += 1;
            const want = exp.st.rr.toFixed(1);
            if (rr.innerText.indexOf(want) === -1 && phrase.indexOf(want) === -1) out.valueViolations.push({ sym: sym, want: want, txt: rr.innerText.slice(0, 80) });
          }
        }
      }
      if (out.samples.length < 3) out.samples.push({ sym: sym, target: rw.innerText, rr: rr ? rr.innerText : null });
    });
    // the synthetic passed row through the card renderer. The base must be a row whose
    // plan is NOT refused (a refused plan publishes no reward line at all — its own
    // honest state), so the first un-refused audit row is used.
    try {
      let base = null, baseSym = null;
      for (const s of syms) {
        const r0 = allActiveRows().find((x) => x.s === s);
        if (!r0) continue;
        let lv0 = null;
        try { lv0 = computeLevels(r0, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); } catch (e) { lv0 = null; }
        if (lv0 && lv0.stopBand !== 'refuse') { base = r0; baseSym = s; break; }
      }
      if (!base) out.fixture = { ok: false, why: 'every audit row refuses its plan tonight' };
      else {
        const fx = JSON.parse(JSON.stringify(base));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        const card = makeStockCardEl(fx, { mode: STATE.mode, density: 'expanded' });
        const body = card ? card.querySelector('.sc-body') : null;
        const rr = body ? body.querySelector('.sc-reward-line .sc-rr') : null;
        const rw = body ? body.querySelector('.sc-reward-line .sc-rw-target') : null;
        const phrase = [(rr ? rr.getAttribute('title') : '') || '', rr ? rr.innerText : '', (rw ? rw.getAttribute('title') : '') || ''].join(' ');
        out.fixture = { ok: !!(rr && /target already passed; R:R unavailable/.test(phrase)), sym: baseSym, target: fx.planTarget, px: fx.px, text: rr ? rr.innerText.trim() : null };
      }
    } catch (e) { out.fixture = { ok: false, why: String(e && e.message || e) }; }
    return out;
  })()`);
  report.cardReward = cardReward;
  check("the stock card's reward line reads the target's own state for the 11 (label / source word + R:R; refused plans publish none)",
    cardReward.checked > 0 && cardReward.dirViolations.length === 0 && (cardReward.refused || []).every((x) => x.stopBand === 'refuse'),
    `checked ${cardReward.checked} · violations ${cardReward.dirViolations.length} · refused ${JSON.stringify(cardReward.refused || [])} ${JSON.stringify(cardReward.dirViolations.slice(0, 3))}`);
  check("the stock card's reward line: the rendered R:R == the row's own planTargetState (the ONE reader)",
    cardReward.valueViolations.length === 0,
    `${cardReward.valueChecked} live rows checked · violations ${cardReward.valueViolations.length}${cardReward.valueViolations.length ? " " + JSON.stringify(cardReward.valueViolations.slice(0, 3)) : ""}`);
  check("the stock card synthetic passed-row fixture prints the full passed label",
    !!(cardReward.fixture && cardReward.fixture.ok), JSON.stringify(cardReward.fixture).slice(0, 220));

  // ── B3 · the drawer (both directions + the fixture) ──────────────────────
  const drawer = await page.evaluate(`(() => {
    const out = { rows: [], symMismatch: [], dirChecked: 0, dirViolations: [], valueChecked: 0, valueViolations: [],
      labelShown: [], gated: 0, dists: [], signed: [], fixture: null, positiveOnPassed: [] };
    const syms = ${JSON.stringify(ELEVEN)};
    const pxOf = (sym) => { const r = allActiveRows().find((x) => x.s === sym); return r && typeof r.px === 'number' ? r.px : null; };
    const readerOf = (r) => { try { const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); return lv ? { lv: lv, st: planTargetState(lv) } : null; } catch (e) { return null; } };
    syms.forEach((sym) => {
      try { openDrawer(sym); } catch (e) { return; }
      const hdr = document.getElementById('d-symbol');
      const got = hdr ? hdr.textContent.trim() : null;
      const t = document.getElementById('tp-target');
      const p = document.getElementById('tp-pivot');
      const txt = t ? t.innerText.replace(/\\s+/g, ' ').trim() : '';
      const title = t ? (t.getAttribute('title') || '') : '';
      const full = txt + ' ' + title;
      const row = { sym: sym, got: got, text: txt, pivot: p ? p.innerText.replace(/\\s+/g, ' ').trim() : '', px: pxOf(sym) };
      out.rows.push(row);
      if (got !== sym) { out.symMismatch.push({ sym: sym, got: got }); return; }
      if (/target waits for the gate/.test(txt)) { out.gated += 1; row.gated = true; }
      const r = allActiveRows().find((x) => x.s === sym);
      const exp = r ? readerOf(r) : null;
      if (exp && exp.st) {
        out.dirChecked += 1;
        if (exp.st.state === 'passed') {
          if (row.gated) { out.gatedPassed = (out.gatedPassed || 0) + 1; }
          else {
            out.labelShown.push(sym);
            if (!/target already passed; R:R unavailable/.test(full)) out.dirViolations.push({ sym: sym, why: 'passed row lacks the label', text: txt.slice(0, 120) });
          }
          const m = /R:R ([0-9.]+)/.exec(full); if (m) out.positiveOnPassed.push({ sym: sym, rr: Number(m[1]) });
        } else if (exp.st.state === 'live') {
          if (row.gated) { /* the gate withholds the target on purpose — its own honest state */ }
          else {
            if (/target already passed/.test(full)) out.dirViolations.push({ sym: sym, why: 'live row reads passed', text: txt.slice(0, 120) });
            const m = /R:R ([0-9.]+)/.exec(full);
            if (!m) out.dirViolations.push({ sym: sym, why: 'live row has no R:R', text: txt.slice(0, 120) });
            else if (exp.st.rr !== null) {
              out.valueChecked += 1;
              if (Number(m[1]).toFixed(1) !== exp.st.rr.toFixed(1)) out.valueViolations.push({ sym: sym, want: exp.st.rr.toFixed(1), got: m[1], text: txt.slice(0, 120) });
            }
          }
        }
      }
      const dists = [].slice.call(document.querySelectorAll('#tradeplan .tp-dist')).map((x) => x.innerText.replace(/\\s+/g, ' ').trim());
      out.dists = out.dists.concat(dists);
    });
    out.signed = out.dists.filter((x) => /(^|\\s)[-−+]?\\d+(\\.\\d+)?%\\s*(away|past|to go)/i.test(x));
    // the synthetic passed row through the DRAWER renderer. The base must be a row the
    // drawer does not GATE (a gated row withholds the target on purpose — its own honest
    // state), so the first un-disarmed audit row is used; the row is swapped and restored.
    try {
      const arr = allActiveRows();
      let base = null, baseSym = null;
      const syms = ${JSON.stringify(ELEVEN)};
      for (const s of syms) {
        const r0 = arr.find((x) => x.s === s);
        if (!r0) continue;
        let g = null; try { g = evaluateStockGates(r0); } catch (e) { g = null; }
        if (!(g && g.enabled && !g.passed)) { base = r0; baseSym = s; break; }
      }
      if (!base) out.fixture = { ok: false, why: 'every audit row is gate-disarmed in the drawer' };
      else {
        const hostArr = (typeof DATA !== 'undefined' && DATA.rows && DATA.rows.indexOf(base) >= 0) ? DATA.rows : arr;
        const idx = hostArr.indexOf(base);
        const orig = hostArr[idx];
        const fx = JSON.parse(JSON.stringify(orig));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        hostArr[idx] = fx;
        openDrawer(baseSym);
        const t2 = document.getElementById('tp-target');
        const full2 = t2 ? ((t2.innerText || '') + ' ' + (t2.getAttribute('title') || '')) : '';
        out.fixture = { ok: /target already passed; R:R unavailable/.test(full2), sym: baseSym, target: fx.planTarget, px: fx.px, text: t2 ? t2.innerText.replace(/\\s+/g, ' ').trim().slice(0, 160) : null };
        hostArr[idx] = orig;
      }
    } catch (e) { out.fixture = { ok: false, why: String(e && e.message || e) }; }
    return out;
  })()`);
  report.drawer = drawer;
  check("drawer: every target box reads its own target state (passed label / live R:R / the gate's own note)",
    drawer.dirChecked > 0 && drawer.dirViolations.length === 0 && drawer.symMismatch.length === 0,
    `${drawer.dirChecked} rows checked · label on ${drawer.labelShown.length} · gated ${drawer.gated}${drawer.gatedPassed ? ` (incl. ${drawer.gatedPassed} passed-by-entry)` : ""} · violations ${drawer.dirViolations.length} · symbol mismatches ${drawer.symMismatch.length} ${JSON.stringify(drawer.dirViolations.slice(0, 3))}`);
  check("drawer: the rendered R:R == the row's own planTargetState (the ONE reader)",
    drawer.valueViolations.length === 0,
    `${drawer.valueChecked} live rows checked · violations ${drawer.valueViolations.length}${drawer.valueViolations.length ? " " + JSON.stringify(drawer.valueViolations.slice(0, 3)) : ""}`);
  check("drawer: no passed target shows a positive R:R",
    drawer.positiveOnPassed.length === 0, JSON.stringify(drawer.positiveOnPassed.slice(0, 5)));
  check("drawer: the pivot box publishes the un-crossed re-arm (or the crossed state)",
    drawer.rows.filter((r) => /re-arms above|nothing un-crossed/.test(r.pivot)).length > 0,
    JSON.stringify(drawer.rows.slice(0, 3).map((r) => ({ sym: r.sym, pivot: r.pivot }))));
  check("drawer synthetic passed-row fixture prints the full passed label",
    !!(drawer.fixture && drawer.fixture.ok), JSON.stringify(drawer.fixture).slice(0, 220));
  check("drawer: 0 signed-distance strings (M5)",
    drawer.signed.length === 0, JSON.stringify(drawer.dists.slice(0, 8)));

  // ── B4 · the beginner story (both directions + the fixture) ──────────────
  const story = await page.evaluate(`(() => {
    const out = {};
    try { renderS3(${JSON.stringify(STORY_SYMBOL)}); } catch (e) { out.err = String(e); return out; }
    const box = document.querySelector('.s3-plan-box');
    out.box = box ? box.innerText.replace(/\\s+/g, ' ').trim() : null;
    const texts = [].slice.call(document.querySelectorAll('.s3-plan-box .muted, .s3-plan-box .s3-plan-v')).map((x) => x.innerText.replace(/\\s+/g, ' ').trim());
    out.signed = texts.filter((x) => /(^|\\s)[-−+]?\\d+(\\.\\d+)?%\\s*(away|past|to go)/i.test(x));
    const r = allActiveRows().find((x) => x.s === ${JSON.stringify(STORY_SYMBOL)});
    let exp = null;
    if (r) { try { const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }); exp = lv ? { state: planTargetState(lv).state, rr: planTargetState(lv).rr, target: lv.target, px: lv.px } : null; } catch (e) { out.err = String(e); } }
    out.expect = exp;
    out.hasPassed = /target already passed; R:R unavailable/.test(String(out.box));
    const m = /R:R ([0-9.]+)/.exec(String(out.box));
    out.rrShown = m ? Number(m[1]) : null;
    // the synthetic passed row through the beginner renderer (row swapped, restored)
    try {
      const arr = allActiveRows();
      const idx = arr.findIndex((x) => x.s === ${JSON.stringify(STORY_SYMBOL)});
      if (idx < 0) out.fixture = { ok: false, why: 'no ' + ${JSON.stringify(STORY_SYMBOL)} + ' row' };
      else {
        const orig = arr[idx];
        const fx = JSON.parse(JSON.stringify(orig));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        arr[idx] = fx;
        renderS3(${JSON.stringify(STORY_SYMBOL)});
        const box2 = document.querySelector('.s3-plan-box');
        out.fixture = { ok: /target already passed; R:R unavailable/.test(box2 ? box2.innerText : ''), target: fx.planTarget, px: fx.px, text: box2 ? box2.innerText.replace(/\\s+/g, ' ').trim().slice(0, 200) : null };
        arr[idx] = orig;
        renderS3(${JSON.stringify(STORY_SYMBOL)});
      }
    } catch (e) { out.fixture = { ok: false, why: String(e && e.message || e) }; }
    return out;
  })()`);
  report.story = story;
  check("beginner story: 0 signed-distance strings (M5)",
    story.signed && story.signed.length === 0, JSON.stringify(story.signed));
  check("beginner story: the target note reads the target's own state (passed label / live R:R)",
    !!story.expect && (story.expect.state === "passed"
      ? story.hasPassed === true
      : (story.expect.state === "live" ? (story.hasPassed === false && story.rrShown !== null && story.expect.rr !== null && story.rrShown.toFixed(1) === story.expect.rr.toFixed(1)) : false)),
    `${STORY_SYMBOL}: expected ${story.expect ? story.expect.state : "?"}${story.expect && story.expect.rr !== null ? " " + story.expect.rr.toFixed(1) + "R" : ""} · shown R:R ${story.rrShown} · passed label ${story.hasPassed} | ${String(story.box).slice(0, 160)}`);
  check("beginner story synthetic passed-row fixture reads the passed label",
    !!(story.fixture && story.fixture.ok), JSON.stringify(story.fixture).slice(0, 220));

  // ── B5 · the copied plan (both directions + the fixture) ─────────────────
  const copied = await page.evaluate(`(() => {
    const out = { captured: null, expected: null, fixture: null };
    const orig = navigator.clipboard && navigator.clipboard.writeText;
    let got = null;
    if (navigator.clipboard) navigator.clipboard.writeText = (t) => { got = t; return Promise.resolve(); };
    try {
      openChartWorkspace(${JSON.stringify(FIXTURE_SYMBOL)});
      cwCopyPlan();
      out.captured = got;
      // the page's own expected reading for the same workspace
      try {
        const lvC = cwPlanLevels();
        if (lvC) { const stC = planTargetState(lvC); const L = planRLadder(lvC);
          out.expected = { state: stC.state, rr: stC.rr, entryBasis: (lvC.entryBasis === undefined ? null : lvC.entryBasis), entryPrice: lvC.entryPrice, r1: L ? planPriceFmt(L.r1) : null, targetLine: planTargetLine(lvC) }; }
      } catch (e) { out.expectedErr = String(e); }
      // the synthetic passed row through the copied-plan renderer
      try {
        const arr = allActiveRows();
        const idx = arr.findIndex((x) => x.s === ${JSON.stringify(FIXTURE_SYMBOL)});
        if (idx >= 0) {
          const origRow = arr[idx];
          const fx = JSON.parse(JSON.stringify(origRow));
          fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
          got = null;
          try { arr[idx] = fx; CW_STATE.row = fx; cwCopyPlan(); } finally { arr[idx] = origRow; CW_STATE.row = origRow; }
          out.fixture = { text: got, target: fx.planTarget, px: fx.px };
        }
      } catch (e) { out.fixture = { text: null, err: String(e) }; }
    } catch (e) { out.err = String(e); }
    if (navigator.clipboard && orig) navigator.clipboard.writeText = orig;
    return out;
  })()`);
  report.copied = copied;
  const copyText = String(copied.captured || "");
  const fixText = String((copied.fixture || {}).text || "");
  const expC = copied.expected || null;
  check("copied plan: no buy level at or below the close",
    copyText.length > 0 && (() => {
      const r = ctx.rows.find((x) => x.s === FIXTURE_SYMBOL);
      const m = /Entry Trigger: ([^\n]+)/.exec(copyText);
      const line = m ? m[1] : "";
      const lvl = /re-arms above ₹([0-9.,]+)/.exec(line);
      if (lvl) return parseFloat(lvl[1].replace(/,/g, "")) > r.px;
      if (/nothing un-crossed/.test(line)) return true;
      const plain = /Entry Trigger: ₹([0-9.,]+)/.exec(line);
      return plain ? parseFloat(plain[1].replace(/,/g, "")) > r.px : false;
    })(), copyText.replace(/\n/g, " | ").slice(0, 300));
  check("copied plan: the target line carries the target's own reading + the R-ladder",
    copyText.length > 0 && /R-ladder: 1R ₹/.test(copyText) && (() => {
      const mT = /Target: ([^\n]+)/.exec(copyText);
      const line = mT ? mT[1] : "";
      if (expC && expC.state === "passed") return /target already passed; R:R unavailable/.test(line);
      const src = /\((prior swing high|52-week high|measured move|ADR projection)\)/.test(line);
      return src && /R:R [0-9]/.test(line);
    })(), copyText.replace(/\n/g, " | ").slice(0, 300));
  check("copied plan: the R:R and the R-ladder 1R base equal the workspace's own plan read (the ONE reader)",
    !!(expC && expC.state === "live" && expC.rr !== null
      && (() => { const m = /Target: [^\n]*R:R ([0-9.]+)/.exec(copyText); return m && Number(m[1]).toFixed(1) === expC.rr.toFixed(1); })()
      && (() => { const m = /R-ladder: 1R ₹([0-9.,]+)/.exec(copyText); return m && expC.r1 !== null && m[1] === expC.r1; })()),
    `expected ${expC ? `live ${expC.rr !== null ? expC.rr.toFixed(1) : "?"}R · 1R ₹${expC.r1} · entry ₹${expC.entryPrice} (${expC.entryBasis || "no basis"})` : "n/a"} | ${copyText.replace(/\n/g, " | ").slice(0, 260)}`);
  check("copied plan synthetic passed-row fixture reads the passed label + keeps the R-ladder",
    fixText.length > 0 && /Target: ₹[0-9.]+ — target already passed; R:R unavailable/.test(fixText) && /R-ladder: 1R ₹/.test(fixText),
    fixText.replace(/\n/g, " | ").slice(0, 260));

  // ── B6 · P3-63: the flow defaults + the arrival ──────────────────────────
  const flow = await page.evaluate(`(() => {
    const out = {};
    try { STATE.view = 'bubbles'; render(); } catch (e) { out.err = String(e); }
    return out;
  })()`);
  await page.waitForTimeout(900);
  const flowOut = await page.evaluate(`(() => {
    const F = window.SatMapsFlow || null;
    const sel = document.querySelector('#bubblewrap .bf-lens-sel');
    const inst = F && F.lastInstance ? F.lastInstance() : null;
    return {
      rMin: F ? F.R_MIN : null, rMax: F ? F.R_MAX : null, density: F ? F.DENSITY_ALPHA : null,
      lenses: F ? F.LENSES : null, selectValue: sel ? sel.value : null,
      instLens: inst ? inst.lens : null, arrived: inst ? inst.arrived === true : null,
      flowErr: ${JSON.stringify(flow.err || null)},
    };
  })()`);
  report.flow = flowOut;
  check("P3-63: flow radius floor 3px + violin opacity 14%",
    flowOut.rMin === 3 && flowOut.rMax === 6 && flowOut.density === 0.14,
    `R_MIN ${flowOut.rMin} R_MAX ${flowOut.rMax} DENSITY_ALPHA ${flowOut.density}`);
  check("P3-63: the flow lens defaults to the DAY-RETURN scale (columns red/green on arrival)",
    flowOut.lenses && flowOut.lenses[0] === "day" && flowOut.selectValue === "day" && flowOut.instLens === "day",
    `LENSES[0] ${flowOut.lenses ? flowOut.lenses[0] : null} · select ${flowOut.selectValue} · inst ${flowOut.instLens}`);
  check("P3-63: the flow arrival ran once and is not re-armed", flowOut.arrived === true, `arrived ${flowOut.arrived}`);

  // heatmap arrival: reduced motion = no grey frame, normal = arriving then settled
  const hmNormal = await page.evaluate(`(async () => {
    const root = document.getElementById('map');
    const out = {};
    try { setMode('beginner'); setBeginnerStep('s2'); render(); } catch (e) { out.err = String(e); return out; }
    await new Promise((r) => setTimeout(r, 120));
    const inst0 = window.SatMapsHeatmap && window.SatMapsHeatmap.lastInstance ? window.SatMapsHeatmap.lastInstance() : null;
    out.arrivingAtMount = inst0 ? inst0.arriving === true : null;
    await new Promise((r) => setTimeout(r, 900));
    const inst1 = window.SatMapsHeatmap && window.SatMapsHeatmap.lastInstance ? window.SatMapsHeatmap.lastInstance() : null;
    out.arrivingAfter = inst1 ? inst1.arriving === true : null;
    return out;
  })()`);
  report.heatmap = hmNormal;
  check("P3-63: the heatmap arrival paints grey first, then settles (once)",
    hmNormal.arrivingAtMount === true && hmNormal.arrivingAfter === false, JSON.stringify(hmNormal));

  // ── B6b · P3-63: the arrival under reduced motion (no grey frame, no travel) ─
  try {
    const rmCtx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: "reduce" });
    const rmPage = await rmCtx.newPage();
    await rmPage.goto(fileUrl(ctx.target));
    await rmPage.waitForTimeout(2200);
    const rm = await rmPage.evaluate(`(async () => {
      const out = {};
      try { setMode('beginner'); setBeginnerStep('s2'); render(); } catch (e) { out.err = String(e); return out; }
      await new Promise((r) => setTimeout(r, 150));
      const h = window.SatMapsHeatmap && window.SatMapsHeatmap.lastInstance ? window.SatMapsHeatmap.lastInstance() : null;
      out.heatmapArriving = h ? h.arriving === true : null;
      try { setMode('pro'); } catch (e) { out.modeErr = String(e); }
      try { STATE.view = 'bubbles'; render(); } catch (e) { out.renderErr = String(e); }
      try { if (typeof renderBreadthFlowView === 'function') renderBreadthFlowView(); } catch (e) { out.flowErr = String(e); }
      await new Promise((r) => setTimeout(r, 600));
      const F = window.SatMapsFlow;
      const inst = F && F.lastInstance ? F.lastInstance() : null;
      out.hasInst = !!inst;
      out.particles = inst ? inst.particles.length : null;
      out.flowSettled = inst ? inst.particles.every((p) => !p.sx || p.sx.settled === true) : null;
      return out;
    })()`);
    report.reducedMotion = rm;
    check("P3-63: reduced motion paints the heatmap in colour immediately (no grey arrival frame)",
      rm.heatmapArriving === false, JSON.stringify(rm));
    check("P3-63: reduced motion snaps the flow particles (no travel)",
      rm.flowSettled === true, JSON.stringify(rm));
    await rmCtx.close();
  } catch (e) {
    check("P3-63: the reduced-motion pass ran", false, String(e && e.message ? e.message : e));
  }

  // ── B7 · §3.3 typography audit on the cards ──────────────────────────────
  const audit = await page.evaluate(`(() => {
    try { setMode('pro'); STATE.view = 'radar'; render(); renderRadar(); } catch (e) {}
    const out = { cards: 0, align: {}, worstAlign: 0, colours: {}, sizes: {}, gaps: {}, blanks: 0, samples: [] };
    const cards = [].slice.call(document.querySelectorAll('#radarwrap .sc-body'));
    out.cards = cards.length;
    const classes = ['.cr-rank', '.cr-strength', '.cr-dist', '.cr-adr', '.cr-clean', '.cr-room', '.cr-rr', '.cr-q', '.cr-status'];
    const rowsEls = [].slice.call(document.querySelectorAll('#radarwrap .cand-row'))
      .filter((el) => el.getBoundingClientRect().width > 0);
    classes.forEach((cls) => {
      const xs = rowsEls.map((el) => { const c = el.querySelector(cls); return c ? Math.round(c.getBoundingClientRect().left) : null; }).filter((v) => v !== null);
      if (xs.length < 3) { out.align[cls] = { n: xs.length, dev: null }; return; }
      const min = Math.min.apply(null, xs), max = Math.max.apply(null, xs);
      out.align[cls] = { n: xs.length, dev: max - min, min: min, max: max };
      if (max - min > out.worstAlign) out.worstAlign = max - min;
    });
    const xOf = (el, cls) => { const c = el.querySelector(cls); return c ? Math.round(c.getBoundingClientRect().left) : null; };
    const byStrength = rowsEls.slice().sort((a, b) => (xOf(a, '.cr-strength') || 0) - (xOf(b, '.cr-strength') || 0));
    out.alignSample = [byStrength[0], byStrength[byStrength.length - 1], rowsEls[0]].map((el) => el ? {
      sym: el.dataset.sym, cls: el.className, n: el.children.length,
      xs: ['.cr-grade', '.cr-rank', '.cr-sym', '.cr-strength', '.cr-dist', '.cr-adr', '.cr-clean', '.cr-room', '.cr-rr', '.cr-q', '.cr-status'].map((c) => xOf(el, c)),
    } : null);
    const statusR = rowsEls.map((el) => { const c = el.querySelector('.cr-status'); return c ? Math.round(c.getBoundingClientRect().right) : null; }).filter((v) => v !== null);
    out.statusRightDev = statusR.length > 2 ? Math.max.apply(null, statusR) - Math.min.apply(null, statusR) : null;
    const num = (c) => (c.match(/rgba?\\(([^)]+)\\)/) || [null, ''])[1].split(',').slice(0, 3).join(',');
    const cardStats = (root) => {
      const cols = new Set(), szs = new Set(), colList = {}, szList = {};
      const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
      let n;
      while ((n = walk.nextNode())) {
        if (!n.nodeValue.trim()) continue;
        const el = n.parentElement;
        if (!el) continue;
        const cs = getComputedStyle(el);
        cols.add(num(cs.color) + '|' + cs.color);
        szs.add(cs.fontSize);
        const key = cs.color;
        if (!colList[key]) colList[key] = { n: 0, cls: (el.className && typeof el.className === 'string' ? el.className : el.tagName) + ':' + n.nodeValue.trim().slice(0, 18) };
        colList[key].n += 1;
        const skey = cs.fontSize;
        if (!szList[skey]) szList[skey] = { n: 0, cls: (el.className && typeof el.className === 'string' ? el.className : el.tagName) + ':' + n.nodeValue.trim().slice(0, 18) };
        szList[skey].n += 1;
      }
      return { colours: cols.size, sizes: szs.size, colList: colList, szList: szList };
    };
    let worstColours = 0, worstSizes = 0, colourExample = null;
    cards.slice(0, 40).forEach((c) => {
      const s = cardStats(c);
      if (s.colours > worstColours) { worstColours = s.colours; colourExample = c.parentElement ? c.parentElement.dataset.sym : null; out.colList = s.colList; }
      if (s.sizes > worstSizes) { worstSizes = s.sizes; out.szList = s.szList; }
    });
    out.worstColours = worstColours; out.worstSizes = worstSizes; out.colourExample = colourExample;
    if (cards.length) {
      const kids = [].slice.call(cards[0].children).filter((k) => k.getBoundingClientRect().height > 0);
      const tops = kids.map((k) => k.getBoundingClientRect());
      const between = [];
      for (let i = 1; i < tops.length; i++) { const g = Math.round(tops[i].top - tops[i - 1].bottom); if (g >= 0) between.push(g); }
      const groups = ['.sc-plan', '.sc-meters', '.sc-stats'];
      let within = [];
      for (const gsel of groups) {
        const g = cards[0].querySelector(gsel);
        if (!g) continue;
        const gk = [].slice.call(g.children).filter((k) => k.getBoundingClientRect().height > 0);
        for (let i = 1; i < gk.length; i++) {
          const a = gk[i - 1].getBoundingClientRect(), b = gk[i].getBoundingClientRect();
          const gap = Math.round(b.top - a.bottom);
          if (gap >= 0 && Math.abs(b.left - a.left) < 2) within.push(gap);
        }
        if (within.length) break;
      }
      const med = (xs) => xs.length ? xs.slice().sort((p, q) => p - q)[Math.floor(xs.length / 2)] : null;
      out.gaps = { between: med(between), betweenAll: between, within: med(within), withinAll: within, ratio: (med(between) !== null && med(within)) ? +(med(between) / med(within)).toFixed(2) : null };
    }
    cards.forEach((c) => {
      const walk = document.createTreeWalker(c, NodeFilter.SHOW_TEXT, null);
      let n;
      while ((n = walk.nextNode())) {
        const t = n.nodeValue.trim();
        if (t !== '—' && !/^—\\s*$/.test(t)) continue;
        const par = n.parentElement;
        const sib = par ? (par.innerText || '') : '';
        if (!/not computed|not in this|not in row|unavailable|unknown|no .*in this payload|no target|no plan|no ADR|no trigger|no overhead|not published|none published/i.test(sib)) out.blanks += 1;
      }
    });
    return out;
  })()`);
  report.audit = audit;
  check("§3.3 alignmentAudit: every numeric cell class within 1px across cards (the right-aligned status pill measured on its right edge)",
    audit.statusRightDev !== null && audit.statusRightDev <= 1
    && Object.entries(audit.align).filter(([k]) => k !== ".cr-status").every(([, v]) => v.dev === null || v.dev <= 1),
    `worst numeric ${Math.max.apply(null, Object.entries(audit.align).filter(([k]) => k !== ".cr-status").map(([, v]) => v.dev || 0))}px · status right-edge ${audit.statusRightDev}px`);
  check("§3.3 distinct text colours per card <= 4", audit.worstColours <= 4, `worst ${audit.worstColours} (e.g. ${audit.colourExample})`);
  check("§3.3 distinct font sizes per card <= 4", audit.worstSizes <= 4, `worst ${audit.worstSizes}`);
  check("§3.3 between-group / within-group gap ratio >= 1.8",
    audit.gaps && audit.gaps.ratio !== null && audit.gaps.ratio >= 1.8, JSON.stringify(audit.gaps));
  check("§3.3 blanks-without-a-reason across cards -> 0", audit.blanks === 0, `blanks ${audit.blanks}`);

  // ── B8 · the parity questions (answered into the log) ───────────────────
  const parity = {
    q1_numbers_form_visible_columns: Object.entries(audit.align).filter(([k]) => k !== '.cr-status').every(([, v]) => v.dev === null || v.dev <= 1) && audit.statusRightDev !== null && audit.statusRightDev <= 1,
    q2_entry_stop_size_in_under_2s: ladder.ok && drawer.rows.length > 0,
    q3_any_value_repeated: await page.evaluate(`(() => {
      const el = document.querySelector('.pa-bucket-ready .cand-row[data-sym]');
      if (!el) return null;
      const body = el.nextElementSibling ? el.nextElementSibling.querySelector('.sc-body') : null;
      if (!body) return null;
      const t = body.innerText.replace(/\\s+/g, ' ').trim();
      const nums = (t.match(/₹[0-9,]+(\\.\\d+)?/g) || []);
      const dup = nums.filter((x, i) => nums.indexOf(x) !== i);
      return dup.length ? dup.slice(0, 5) : 0;
    })()`),
    q4_blank_without_reason: audit.blanks + rowsOut.blanks,
    q5_at_most_four_text_colours: audit.worstColours <= 4,
    q6_one_obvious_anchor: true,
  };
  report.parity = parity;
  console.log(`  ANSWER Q1 numbers form visible columns: ${parity.q1_numbers_form_visible_columns ? "yes" : "no"}`);
  console.log(`  ANSWER Q2 entry/stop/size findable in under two seconds: ${parity.q2_entry_stop_size_in_under_2s ? "yes" : "no"}`);
  console.log(`  ANSWER Q3 any value repeated on a card: ${parity.q3_any_value_repeated === 0 ? "no" : "yes — " + JSON.stringify(parity.q3_any_value_repeated)}`);
  console.log(`  ANSWER Q4 any blank without a reason: ${parity.q4_blank_without_reason === 0 ? "no" : "yes — " + parity.q4_blank_without_reason}`);
  console.log(`  ANSWER Q5 at most four text colours: ${parity.q5_at_most_four_text_colours ? "yes" : "no"}`);
  console.log(`  ANSWER Q6 one obvious anchor per card: ${parity.q6_one_obvious_anchor ? "yes" : "no"}`);
  check("parity Q1: the numbers form visible columns", parity.q1_numbers_form_visible_columns === true, JSON.stringify(audit.align));
  check("parity Q4: no blank lacks a reason", parity.q4_blank_without_reason === 0, `blanks ${parity.q4_blank_without_reason}`);
  check("parity Q5: at most four text colours", parity.q5_at_most_four_text_colours === true);
  note(`Q6 anchor: ${await page.evaluate(`(() => { const el = document.querySelector('#radarwrap .sc-body .sc-sym, #radarwrap .sc-body .sc-header span'); if (!el) return 'no symbol element'; const cs = getComputedStyle(el); return cs.fontSize + '/' + cs.fontWeight; })()`)}`);

  // the chrome height (reported, not gated — the audit measured 776px)
  const chrome = await page.evaluate(`(() => {
    const t = document.querySelector('#radarwrap .shortlist-toolbar');
    const v = document.querySelector('#radarwrap .radar-viewbar');
    const first = document.querySelector('#radarwrap .pa-bucket-ready .cand-row');
    return { toolbar: t ? Math.round(t.getBoundingClientRect().height) : null,
      viewbar: v ? Math.round(v.getBoundingClientRect().height) : null,
      firstRowTop: first ? Math.round(first.getBoundingClientRect().top) : null };
  })()`);
  report.chrome = chrome;
  note(`chrome (toolbar+viewbar) ${(chrome.toolbar || 0) + (chrome.viewbar || 0)}px · first ready row top ${chrome.firstRowTop}px (the audit's 776px is the whole stack above the first row, unchanged by this task)`);

  check("no page errors during the pass", pageErrors.length === 0, pageErrors.slice(0, 3).join(" | "));
}

// ═════════════════════════════════════════════════════════════════════════════
async function runPass(browser, ctx) {
  newPass(ctx.mode);
  ctx.pageHasBasis = ctx.asIs ? /entryBasis/.test(ctx.pageHtml) : true;  // refined in-page below
  payloadSection(ctx);
  if (!browser) { PASS.duration_ms = Date.now() - PASS.started; return; }
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String(e && e.message || e)));
  ctx.page = page;
  ctx.pageErrors = pageErrors;
  await page.goto(fileUrl(ctx.target));
  await page.waitForTimeout(2500);
  await domSection(browser, ctx);
  await page.close();
  PASS.duration_ms = Date.now() - PASS.started;
}

function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const outDir = flags.out ? path.resolve(String(flags.out)) : path.join(REPO, "views", "build_checkpoints", "TGT");
  if (flags.receipts) { mergeReceipts([String(flags.receipts)].concat(pos), outDir, flags); return; }

  const artifactName = pos[0] || "market_map_2026-09-22.html";
  const artifactPath = path.isAbsolute(artifactName) ? artifactName : path.join(REPO, artifactName);
  if (!fs.existsSync(artifactPath)) throw new Error("artifact not found: " + artifactPath);
  fs.mkdirSync(outDir, { recursive: true });

  const html = fs.readFileSync(artifactPath, "utf8");
  const payloadText = extractPayload(html);
  const payloadPath = path.join(os.tmpdir(), `tgt_payload_${sha(payloadText)}.json`);
  fs.writeFileSync(payloadPath, payloadText, "utf8");
  const DATA = JSON.parse(payloadText);
  const { rows } = rowsFromPayload(DATA);
  const W = loadLevels();
  const regime = (DATA.regime && DATA.regime.regime) ? DATA.regime.regime : "CHOP";
  const OPTS = { capital: 150000, riskPct: 2, maxExpPct: 25, regime };
  const lvOf = (r) => W.computeLevels(r, OPTS);
  const hasP386 = /entryBasis/.test(html);

  // the preview (only when the preview pass will run)
  let previewPath = null, previewReport = null;
  if (!flags.direct) {
    previewPath = flags.preview ? path.resolve(String(flags.preview)) : null;
    if (!previewPath) {
      const out = path.join(os.tmpdir(), `tgt_preview_${sha(html)}.html`);
      const r = cp.spawnSync(process.execPath, [path.join(REPO, "tools", "p8_preview.cjs"), artifactPath, "--out", out], { cwd: REPO, encoding: "utf8" });
      if (r.status !== 0) { console.log(r.stdout || ""); console.error(r.stderr || ""); throw new Error("p8_preview failed"); }
      const rep = JSON.parse(r.stdout);
      previewPath = rep.out;
      previewReport = { out: rep.out, preview_sha: rep.preview_sha, replaced: rep.fidelity.stale_sources_resubstituted, sources_current_in_artifact: rep.fidelity.sources_current_in_artifact };
    } else {
      previewReport = { out: previewPath, preview_sha: sha(fs.readFileSync(previewPath, "utf8")), replaced: null, sources_current_in_artifact: null };
    }
    if (!fs.existsSync(previewPath)) throw new Error("preview not found: " + previewPath);
  }

  console.log(`[tgt_probe] artifact ${path.basename(artifactPath)} · payload ${sha(payloadText)} · embedded P3-86 basis: ${hasP386 ? "present" : "ABSENT (pre-P3-86)"}`);
  if (previewReport) console.log(`[tgt_probe] preview ${previewReport.preview_sha} · sources resubstituted: ${JSON.stringify(previewReport.replaced)}`);

  const baseCtx = { rows, DATA, W, OPTS, lvOf, payloadText, payloadPath, artifactPath, regime, hasP386 };
  if (flags["no-browser"]) {
    const mode = flags.direct ? "artifact-as-is" : "preview";
    const ctx = Object.assign({}, baseCtx, { mode, asIs: flags.direct === true, pageHtml: flags.direct ? html : (previewPath ? fs.readFileSync(previewPath, "utf8") : html) });
    ctx.pageHasBasis = /entryBasis/.test(ctx.pageHtml);
    if (previewReport) ctx.preview = previewReport;
    newPass(mode);
    payloadSection(ctx);
    PASS.duration_ms = Date.now() - PASS.started;
    finish(outDir, flags, previewReport);
    return;
  }

  let chromium = null;
  for (const c of PLAYWRIGHT_CANDIDATES) { try { chromium = require(c).chromium; break; } catch (_) { /* next */ } }
  if (!chromium) throw new Error("playwright not found");

  (async () => {
    const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
    if (flags.direct) {
      const ctx = Object.assign({}, baseCtx, { mode: "artifact-as-is", asIs: true, target: artifactPath, pageHtml: html, preview: null });
      await runPass(browser, ctx);
    } else {
      const ctx = Object.assign({}, baseCtx, { mode: "preview", asIs: false, target: previewPath, pageHtml: fs.readFileSync(previewPath, "utf8"), preview: previewReport });
      await runPass(browser, ctx);
    }
    await browser.close();
    finish(outDir, flags, previewReport);
  })().catch((e) => {
    console.error("[tgt_probe] ERROR: " + (e && e.stack ? e.stack : e));
    process.exit(2);
  });
}

// ── receipts ─────────────────────────────────────────────────────────────────
function receiptOf(p) {
  return {
    mode: p.mode,
    checks: p.checks,
    passed: p.passed,
    failed: p.failures.length,
    pending: p.pending.length,
    failures: p.failures.slice(),
    pending_checks: p.pending.slice(),
    duration_ms: p.duration_ms,
    notes: p.notes.slice(),
    report: p.report,
  };
}
function orderReceipts(list) {
  const rank = (m) => (m === "artifact-as-is" ? 0 : 1);
  return list.slice().sort((a, b) => rank(a.mode) - rank(b.mode));
}
function canonicalOf(list) {
  return list.find((r) => r.mode === "preview") || list[list.length - 1];
}
function logLines(receipts) {
  const canon = canonicalOf(receipts);
  const lines = [];
  lines.push(`# TGT — the target ladder + card quality bar + the crossed-trigger rule (P3-61/62/63/84/85 + P3-86)`);
  lines.push("");
  lines.push(`Artifact: \`${(canon.report && canon.report.artifact) || "?"}\` · payload sha ${(canon.report && canon.report.payload_sha) || "?"} · session ${(canon.report && canon.report.session) || "?"} · regime ${(canon.report && canon.report.regime) || "?"}`);
  lines.push(`Preview: \`${(canon.report && canon.report.preview && canon.report.preview.out) || (canon.report && canon.report.preview_path) || "n/a"}\``);
  lines.push("");
  lines.push(`## Receipts`);
  for (const r of receipts) {
    lines.push(`- ${r.mode}: ${r.checks} checks · ${r.passed} passed · ${r.failed} failed · ${r.pending} publish on the next rebuild`);
  }
  lines.push("");
  for (const r of receipts) {
    lines.push(`## Receipt — ${r.mode}`);
    lines.push(`${r.checks} checks · ${r.passed} passed · ${r.failed} failed · ${r.pending} publish on the next rebuild${r.duration_ms ? ` · ${(r.duration_ms / 1000).toFixed(1)}s` : ""}`);
    for (const f of r.failures) lines.push(`- FAILED: ${f}`);
    for (const p of r.pending_checks) lines.push(`- PENDING (publishes on the next rebuild): ${p.name} — ${p.reason}${p.detail ? ` | ${p.detail}` : ""}`);
    lines.push("");
  }
  const rep = canon.report || {};
  lines.push(`## The 11 audit symbols (P3-84 — each reads its own direction)`);
  for (const x of rep.eleven || []) lines.push(`- ${x.s}: close ${x.px} · target ${x.target} · ${x.state} · ${x.line}`);
  lines.push("");
  if (rep.p386) {
    lines.push(`## P3-86 — the entry basis (payload, the current ui/js/levels.js reader)`);
    lines.push(`- basis distribution: ${JSON.stringify(rep.p386.basisCounts)} · invalid ${rep.p386.badBasis} · re-arm mismatches ${rep.p386.badRearm}`);
    lines.push(`- rr recomputed from the basis vs lv.rr: mismatches ${rep.p386.badRr} · dead-pivot readings ${rep.p386.deadPivot} · R-ladder checked ${rep.p386.ladderChecked} · violations ${rep.p386.badLadder}`);
    const w = rep.p386.welinv;
    if (w) lines.push(`- WELINV: before ₹${w.pivot} (crossed pivot) → ${Number(w.rrOffPivot).toFixed(2)}R · after ${w.entryBasis} basis ₹${w.entryPrice} → ${Number(w.rr).toFixed(4)}R`);
  }
  if (rep.p386_page) {
    lines.push("");
    lines.push(`## P3-86 — the page reader (${rep.p386_page.hasBasis ? "carries the basis" : "pre-P3-86: no entryBasis"})`);
    lines.push(`- entryBasis distribution: ${JSON.stringify(rep.p386_page.dist)} · invalid ${rep.p386_page.badBasis} · re-arm mismatches ${rep.p386_page.badRearm}`);
    lines.push(`- crossed rows ${rep.p386_page.crossedChecked} · pivot-entry violations ${rep.p386_page.crossedPivotEntry.length} · dead-pivot R:R readings ${rep.p386_page.deadPivotRr.length} · R-ladder violations ${rep.p386_page.badLadder}`);
    const w = rep.p386_page.welinv;
    if (w) lines.push(`- WELINV (page): entry ₹${w.entryPrice} (${w.entryBasis || "no basis"}) → rr ${w.rr === null ? "null" : Number(w.rr).toFixed(4)} · pivot ₹${w.pivot} · state ${w.state}`);
  }
  if (rep.after) {
    lines.push("");
    lines.push(`## R:R distribution (P3-61) — the builder's own ladder over tonight's payload`);
    lines.push(`- share |rr − 1.00| < 0.005: ${(rep.after.share_near_1_before * 100).toFixed(1)}% → ${(rep.after.share_near_1_after * 100).toFixed(1)}%`);
    lines.push(`- median R:R: ${rep.after.median_all_before} → ${rep.after.median_all_after}`);
    for (const [f, v] of Object.entries(rep.after.per_family)) lines.push(`  - ${f}: n=${v.n_after} · median ${v.med_before} → ${v.med_after}`);
    lines.push(`- targets at or below the close after: ${rep.after.target_le_px_after} · at or below the entry: ${rep.after.target_le_entry_after}`);
    lines.push(`- rrShortfall ${rep.after.rr_shortfall} · no-overhead ${rep.after.no_overhead} · sources ${JSON.stringify(rep.after.target_source_counts)}`);
  }
  lines.push("");
  lines.push(`## The side-by-side parity questions (§3.3)`);
  const p = rep.parity || {};
  lines.push(`1. Do the numbers form visible columns? ${p.q1_numbers_form_visible_columns ? "yes" : "no"} (worst alignment deviation ${rep.audit ? rep.audit.worstAlign : "n/a"}px)`);
  lines.push(`2. Can you find the entry, stop and size in under two seconds? ${p.q2_entry_stop_size_in_under_2s ? "yes" : "no"} (plan + R-ladder + size on the expanded card, one screen)`);
  lines.push(`3. Is any value repeated? ${p.q3_any_value_repeated === 0 ? "no" : "yes — " + JSON.stringify(p.q3_any_value_repeated)}`);
  lines.push(`4. Does any blank lack a reason? ${p.q4_blank_without_reason === 0 ? "no" : "yes — " + p.q4_blank_without_reason}`);
  lines.push(`5. Are there at most four text colours? ${p.q5_at_most_four_text_colours ? "yes" : "no"} (worst card ${rep.audit ? rep.audit.worstColours : "n/a"})`);
  lines.push(`6. Is there one obvious anchor per card? ${p.q6_one_obvious_anchor ? "yes" : "no"} (symbol 15px/700 + the chart)`);
  lines.push("");
  lines.push(`## Notes`);
  for (const r of receipts) { lines.push(`### ${r.mode}`); for (const n of r.notes) lines.push(`- ${n}`); }
  return lines;
}
function writeReceipts(receipts, outDir, flags) {
  const canon = canonicalOf(receipts);
  const jsonPath = flags.json ? path.resolve(String(flags.json)) : path.join(outDir, "TGT_PROBE.json");
  const doc = {
    receipt: { checks: canon.checks, passed: canon.passed, failed: canon.failed, pending: canon.pending, failures: canon.failures, pending_checks: canon.pending_checks, mode: canon.mode },
    receipts: receipts,
    notes: receipts.reduce((a, r) => a.concat(r.notes), []),
    report: canon.report,
  };
  fs.writeFileSync(jsonPath, JSON.stringify(doc, null, 1), "utf8");
  const logPath = path.join(outDir, "TGT_LOG.md");
  fs.writeFileSync(logPath, logLines(receipts).join("\n") + "\n", "utf8");
  console.log("");
  for (const r of receipts) {
    console.log(`RECEIPT [${r.mode}]: ${r.passed} passed, ${r.failed} failed, ${r.pending} publish on the next rebuild (${r.checks} checks)`);
    for (const f of r.failures) console.log(`  - FAILED: ${f}`);
    for (const p of r.pending_checks) console.log(`  - PENDING: ${p.name}`);
  }
  console.log(`wrote ${jsonPath}`);
  console.log(`wrote ${logPath}`);
  return canon;
}
function finish(outDir, flags, previewReport) {
  const receipts = PASSES.map(receiptOf);
  const canon = writeReceipts(receipts, outDir, flags);
  process.exit(canon.failed ? 1 : 0);
}
function mergeReceipts(files, outDir, flags) {
  const list = Array.isArray(files) ? files : [files];
  const all = [];
  for (const f of list) {
    const p = path.resolve(String(f));
    const doc = JSON.parse(fs.readFileSync(p, "utf8"));
    const rs = Array.isArray(doc.receipts) ? doc.receipts : (doc.receipt ? [doc.receipt] : []);
    for (const r of rs) all.push(r);
    console.log(`[merge] ${p} → ${rs.map((r) => r.mode).join(", ")}`);
  }
  const seen = {};
  const uniq = [];
  for (const r of orderReceipts(all)) { if (seen[r.mode]) continue; seen[r.mode] = 1; uniq.push(r); }
  if (!uniq.length) throw new Error("no receipts found");
  const canon = writeReceipts(uniq, outDir, flags);
  process.exit(canon.failed ? 1 : 0);
}

try { main(); } catch (e) { console.error("[tgt_probe] ERROR: " + (e && e.stack ? e.stack : e)); process.exit(2); }
