#!/usr/bin/env node
/* tools/cards_merit.cjs — the MERIT tier: which card tile earns the extra content.
 *
 * Why this exists (2026-09-26). Porting the hero-map tier ladder onto the card grid
 * gave EVERY tile tier B: the tiles are 70x30 and the spec's C/D thresholds need
 * 40px / 52px of HEIGHT, so `tierFor` (which requires BOTH dimensions) capped
 * everything at B. The strata rendered, but the RS ring, the Rs/ADR line and the
 * entry-style line were unreachable — a green suite and an invisible feature, for
 * the third time today.
 *
 * The fix is NOT to shrink the thresholds (a 30px tile cannot host a ring AND a
 * money line AND a style note without turning to mush — the hero spec's own risk
 * section says exactly this). The fix is that a tile's MERIT, not only its size,
 * earns the detail: a name in the Focus Zone, or a big liquid name, deserves the
 * ring and the entry-style line even at 30px. The size ladder still applies as a
 * CEILING — a small tile never gets more content than its box can hold.
 *
 * Slices the same CARDS TILE GEOMETRY block out of app.js by its two literal
 * markers and evaluates it in a sandbox, so this tests the SHIPPED code.
 *
 * Node rules (absolute): run plain foreground, never backgrounded, never piped.
 * "stdin is not a tty" kills any backgrounded or piped Node process.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const APP_JS = path.join(REPO, "ui/js/app.js");

let passed = 0, failed = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { passed++; console.log(`  ok    ${name}${detail ? "  [" + detail + "]" : ""}`); }
  else { failed++; failures.push(name + (detail ? "  [" + detail + "]" : "")); console.log(`  FAIL  ${name}${detail ? "  [" + detail + "]" : ""}`); }
}

const MARK_START = "// CARDS TILE GEOMETRY — CORE START";
const MARK_END = "// CARDS TILE GEOMETRY — CORE END";
const src = fs.readFileSync(APP_JS, "utf8");
function countOf(hay, needle) { let n = 0, i = 0; while ((i = hay.indexOf(needle, i)) !== -1) { n++; i += needle.length; } return n; }
const startHits = countOf(src, MARK_START), endHits = countOf(src, MARK_END);
check("app.js carries the CARDS TILE GEOMETRY markers exactly once each",
  startHits === 1 && endHits === 1, `start=${startHits} end=${endHits}`);
if (startHits !== 1 || endHits !== 1) {
  console.log("");
  console.log(`RECEIPT: ${passed} passed, ${failed} failed  (the shipped block is not in app.js yet)`);
  process.exit(1);
}
const SLICE = src.slice(src.indexOf(MARK_START), src.indexOf(MARK_END));
const mod = { exports: {} };
const win = {};
new Function("window", "module", SLICE + "\nreturn module.exports;")(win, mod);
const { meritTier } = mod.exports;

check("slice exports meritTier(row, sizeTier)", typeof meritTier === "function");

if (typeof meritTier === "function") {
  const T = meritTier;

  // ── a plain row earns nothing extra, whatever its size ──────────────────
  const plain = { fz: null, setups: [], adtvCr: 5, planPivot: null, rs63Pctile: 40 };
  check("a plain row with no setup is A regardless of size", T(plain, "D") === "A", `D -> ${T(plain, "D")}`);
  check("a plain row with no setup is A even at tier A size", T(plain, "A") === "A", `A -> ${T(plain, "A")}`);

  // ── the size ladder is a CEILING: merit can raise, never lower ──────────
  check("merit cannot raise a tier above the size ladder's ceiling",
    T({ fz: { status: "Ready" }, setups: ["EP"], adtvCr: 900, planPivot: 10 }, "A") === "A",
    `size A, high merit -> ${T({ fz: { status: "Ready" }, setups: ["EP"], adtvCr: 900, planPivot: 10 }, "A")}`);

  // ── a row with a plan earns C (ring + RS/RV line) ──────────────────────
  const withPlan = { fz: null, setups: ["EP"], adtvCr: 50, planPivot: 100, rs63Pctile: 90 };
  check("a row with a plan pivot and a setup earns C at tier-B size", T(withPlan, "B") === "C", `B -> ${T(withPlan, "B")}`);

  // ── a big liquid name with a plan earns D (money + style line) ─────────
  const big = { fz: null, setups: ["EP"], adtvCr: 400, planPivot: 100, rs63Pctile: 95 };
  check("a large, liquid, planned name earns D at tier-B size", T(big, "B") === "D", `B -> ${T(big, "B")}`);

  // ── a Focus Zone name is at least C even with no plan on the row ───────
  const fzOnly = { fz: { status: "Ready" }, setups: null, adtvCr: 3, planPivot: null, rs63Pctile: 10 };
  check("a Focus Zone name earns C even with no plan pivot", T(fzOnly, "B") === "C", `B -> ${T(fzOnly, "B")}`);

  // ── null-safety: every field may be missing (R3) ────────────────────────
  check("a row of all nulls is A, not a crash", T({ fz: null, setups: null, adtvCr: null, planPivot: null, rs63Pctile: null }, "B") === "A");
  check("a completely empty row is A", T({}, "D") === "A");
  check("an undefined row is A", T(undefined, "D") === "A");

  // ── monotone: more merit never lowers the tier ─────────────────────────
  const order = { A: 0, B: 1, C: 2, D: 3 };
  const base = { fz: null, setups: [], adtvCr: 1, planPivot: null, rs63Pctile: 10 };
  const meritSeq = [
    base,
    { ...base, planPivot: 10, setups: ["EP"] },
    { ...base, fz: { status: "Ready" } },
    { ...base, fz: { status: "Ready" }, adtvCr: 500, planPivot: 10, setups: ["EP"] },
  ];
  const seq = meritSeq.map((r) => T(r, "B"));
  let monoBad = null;
  for (let i = 1; i < seq.length; i++) {
    if (order[seq[i]] < order[seq[i - 1]]) monoBad = monoBad || `${seq[i - 1]} -> ${seq[i]}`;
  }
  check("adding merit never lowers the tier", monoBad === null, monoBad || seq.join(" -> "));

  // ── it must never invent a tier letter ─────────────────────────────────
  const letters = new Set(seq.concat([T(plain, "A"), T(big, "D")]));
  check("only A/B/C/D are ever returned", [...letters].every((x) => "ABCD".includes(x)), [...letters].join(","));

  // ── the reason a row earned it, for the tooltip ────────────────────────
  const why = T(plain, "A", true);
  check("a third argument requests a reason string", typeof why === "string" && why.length > 0, JSON.stringify(why));
  check("a plain row's reason says there is no setup", /no setup/i.test(why), JSON.stringify(why));
  const whyD = T(big, "B", true);
  check("a D row's reason names the money and the plan", /cr|liquid|size/i.test(whyD) && /plan|setup/i.test(whyD), JSON.stringify(whyD));
}

console.log("");
console.log(`RECEIPT: ${passed} passed, ${failed} failed`);
if (failed) { for (const f of failures) console.log("  - " + f); }
process.exit(failed ? 1 : 0);
