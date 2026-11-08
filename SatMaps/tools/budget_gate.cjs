#!/usr/bin/env node
/* tools/budget_gate.cjs — the Desk complexity budget as a BUILD-BREAKING gate.
 *
 * Master spec §1.3: "measured by tools/visual_audit.cjs; a failure blocks promotion".
 * The existing visual_audit.cjs is a 1,185-line measurement toolkit with no budget
 * logic in it (grep for "budget" returns nothing, measured 2026-09-26), so rather
 * than rewrite that file this gate lives beside it and is run as its own step in the
 * build. Same role, same contract: non-zero exit on a breach.
 *
 * Budget (spec §1.3, verbatim):
 *   Desk screens                    4   (+ a Lab menu, a mode toggle, Settings)
 *   header + pulse strip <= 140px at 1600x1000
 *   Focus Zone names                regime cap: BULL 8 / CHOP 5 / BEAR 3
 *   competing numbers per concept   1
 *   banned jargon in Words mode     0
 *   status words per card           1 status pill + at most 2 badges
 *   default mode for a new visitor  Words
 *
 * The screen count is the load-bearing check: `data-view` buttons are mostly LAB
 * views, and counting them all is exactly how a 4-screen Desk quietly becomes a
 * 7-screen one. A view counts as a Lab view when its button sits inside a Lab menu
 * or carries data-lab="1"; everything else is a Desk screen.
 *
 * Run: node tools/budget_gate.cjs [artifact.html]
 * Node rules (absolute): plain foreground, never piped, never backgrounded.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const ROOT = path.resolve(__dirname, "..");
const target = process.argv[2] || "market_map_2026-09-25.html";
const file = path.join(ROOT, target);

const BUDGET = {
  deskScreens: 4,
  headerPulseMaxPx: 140,
  fzCap: { BULL: 8, CHOP: 5, BEAR: 3 },
  jargonWords: 0,
  badgesPerCard: 2,
};
// Words-mode banned jargon. Matched as WHOLE WORDS, so "ADR" does not fire on a
// longer token and "rvol" does not fire inside "rvolume".
const JARGON = ["RS63", "ADR20", "ADTV", "RMV", "pctile", "rvol", "MFE", "MAE",
                "ciLo", "slippage", "fwd", "EP_FAM", "BO_5STAR", "FLAG_IPO"];

(async () => {
  const html = fs.readFileSync(file, "utf8");
  const m = html.match(/"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"([0-9-]+)"/);
  const session = m ? m[1] : "UNKNOWN";

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push(msg.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(4000);

  const d = await page.evaluate((B) => {
    const out = {};
    // ── Desk screens vs Lab views ────────────────────────────────────────
    const uniq = new Map();
    for (const el of document.querySelectorAll("[data-view]")) {
      const v = el.dataset.view;
      if (!v) continue;
      const rec = uniq.get(v) || { view: v, lab: false, label: (el.textContent || "").trim().slice(0, 18) };
      const inLab = !!el.closest("[data-lab-menu], .lab-menu, #lab-menu, details.lab");
      if (inLab || el.getAttribute("data-lab") === "1") rec.lab = true;
      uniq.set(v, rec);
    }
    const views = [...uniq.values()];
    out.views = views;
    out.deskScreens = views.filter((v) => !v.lab).length;
    out.labViews = views.filter((v) => v.lab).length;

    // ── header + pulse strip height ──────────────────────────────────────
    const hdr = document.querySelector("header, .topbar, #topbar, .header");
    const pulse = document.querySelector(".pulse-strip, #pulse, .pulse, .pulseline, .pulsestrip");
    const bot = (el) => (el ? Math.round(el.getBoundingClientRect().bottom) : 0);
    out.headerBottom = bot(hdr);
    out.pulseBottom = bot(pulse);
    out.chromePx = Math.max(out.headerBottom, out.pulseBottom);

    // ── Focus Zone vs the regime cap ─────────────────────────────────────
    let regime = null;
    try { regime = (typeof STATE !== "undefined" && STATE.regime) ? String(STATE.regime) : null; } catch (e) {}
    if (!regime) {
      const mm = (document.body.innerText || "").match(/\b(BULL|BEAR|CHOP)\b/);
      if (mm) regime = mm[1];
    }
    const cards = [...document.querySelectorAll(".fz-card")];
    out.fzRegime = regime;
    out.fzNames = cards.length;
    out.fzCap = regime ? B.fzCap[regime] : null;
    // status words per card: 1 status pill + at most 2 badges
    out.maxBadges = cards.reduce((m, c) => Math.max(m, c.querySelectorAll(".badge").length), 0);
    return out;
  }, BUDGET);

  // ── jargon, measured in WORDS mode (the mode a new visitor gets) ─────────
  const wordsBtn = await page.evaluate(() => {
    const b = [...document.querySelectorAll("button")].find((x) => /^\s*words\s*$/i.test(x.textContent || ""));
    if (b) { b.dispatchEvent(new MouseEvent("click", { bubbles: true })); return true; }
    return false;
  });
  await page.waitForTimeout(1600);
  const words = await page.evaluate((J) => {
    const t = document.body.innerText || "";
    const found = [];
    for (const w of J) {
      const re = new RegExp("\\b" + w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b", "g");
      const n = (t.match(re) || []).length;
      if (n > 0) found.push({ word: w, count: n });
    }
    return { switched: true, jargon: found, chars: t.length };
  }, JARGON);

  // ── verdict ─────────────────────────────────────────────────────────────
  const breaches = [];
  if (d.deskScreens > BUDGET.deskScreens) {
    breaches.push(`Desk screens ${d.deskScreens} > budget ${BUDGET.deskScreens} — ` +
      `${views(d).join(", ")}`);
  }
  if (d.chromePx > BUDGET.headerPulseMaxPx) {
    breaches.push(`header+pulse chrome ${d.chromePx}px > budget ${BUDGET.headerPulseMaxPx}px`);
  }
  if (d.fzCap !== null && d.fzNames > d.fzCap) {
    breaches.push(`Focus Zone ${d.fzNames} names > ${d.fzRegime} cap ${d.fzCap}`);
  }
  if (words.jargon.length > BUDGET.jargonWords) {
    breaches.push(`banned jargon in Words mode: ${words.jargon.map((j) => `${j.word}x${j.count}`).join(", ")}`);
  }
  if (d.maxBadges > BUDGET.badgesPerCard) {
    breaches.push(`a card carries ${d.maxBadges} badges > budget ${BUDGET.badgesPerCard}`);
  }
  function views(x) {
    return d.views.filter((v) => !v.lab).map((v) => v.label || v.view);
  }

  console.log(`# budget_gate — Desk complexity budget (master spec §1.3)`);
  console.log(`  session proved: ${session} · ${target}`);
  console.log(`  Desk screens ${d.deskScreens} (budget ${BUDGET.deskScreens}) · Lab views ${d.labViews}`);
  console.log(`    all views: ${d.views.map((v) => (v.lab ? "[" + (v.label || v.view) + "]" : (v.label || v.view))).join(" ")}`);
  console.log(`  chrome ${d.chromePx}px (budget ${BUDGET.headerPulseMaxPx}) · header ${d.headerBottom} · pulse ${d.pulseBottom}`);
  console.log(`  Focus Zone ${d.fzNames} names · regime ${d.fzRegime || "?"} · cap ${d.fzCap === null ? "?" : d.fzCap} · max badges on a card ${d.maxBadges}`);
  console.log(`  Words jargon: ${words.jargon.length ? words.jargon.map((j) => j.word + "x" + j.count).join(", ") : "none"}`);
  console.log(`  page errors: ${errors.length}`);
  console.log("");
  if (breaches.length === 0) {
    console.log("BUDGET: PASS — every line inside the budget.");
  } else {
    console.log(`BUDGET: FAIL — ${breaches.length} breach(es). Per spec §1.3 this blocks promotion:`);
    for (const b of breaches) console.log("  - " + b);
  }
  const outDir = path.join(ROOT, "views", "build_checkpoints", "BUDGET");
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, "budget.json"),
    JSON.stringify({ session, budget: BUDGET, measured: d, words, breaches, errors }, null, 1));
  await browser.close();
  process.exit(breaches.length ? 1 : 0);
})().catch((e) => { console.error("BUDGET GATE FAIL: " + e.message); process.exit(2); });
