/*
 * S-70 — V70-06 follow-on: Health and journal PLACEMENT evidence.
 *
 * The orch22 receipt (design/S70_BUDGET_RAIL_FIX_2026-10-06.md) lists as open:
 * "Journal placement and Health were not captured at all this fire."
 *
 * The cold review asserts Health's TEXT (`data-role="analyst-health"` contains
 * model/cost/rejections) and that Accept/Dismiss append a journal row — both are
 * DOM assertions. V70-06 was raised precisely because a DOM assertion was
 * standing in for visual evidence: the drawer_row capture showed TODAY with no
 * drawer while every DOM check passed.
 *
 * So this probe does what V70-06 demanded of the drawer:
 *   1. finds the Health block on the LIVE page and screenshots it;
 *   2. Accepts a real proposal and screenshots where the journal actually
 *      renders in the page (not just the in-memory array);
 *   3. hit-tests each captured surface with elementFromPoint so a covered or
 *      off-screen element cannot pass a bounds check and produce an empty
 *      capture — the exact defect that made the first orch17 probe lie.
 *
 * CLI: <node> tools/s70_health_journal_evidence.cjs <artifact.html> [outdir] [fixtures.json]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2];
if (!artifact) { console.error("usage: s70_health_journal_evidence.cjs <artifact.html> [outdir] [fixtures.json]"); process.exit(2); }
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70/healthjournal");
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

const report = { artifact: path.basename(artifact), at: new Date().toISOString(), checks: [], failures: [], consoleErrors: [], pageErrors: [] };
let pass = 0, fail = 0;
function ck(name, ok, detail) {
  const d = detail === undefined ? "" : String(detail).slice(0, 240);
  report.checks.push({ name, ok: !!ok, detail: d });
  if (ok) { pass++; console.log("PASS  " + name + (d ? "  (" + d + ")" : "")); }
  else { fail++; report.failures.push(name + " :: " + d); console.log("FAIL  " + name + "  (" + d + ")"); }
}

/* Same injection contract as the cold review: swap the document, drop the
   surfaces that read it, re-boot. Fixtures are LABELED test documents. */
async function inject(page, key) {
  await page.evaluate((doc) => {
    window.__SATMAPS_S69_PACK__ = doc.pack || null;
    window.__SATMAPS_S69_REPORT__ = doc.report || null;
    window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach((n) => n.parentNode && n.parentNode.removeChild(n));
    const b = document.getElementById("btn-open-briefing");
    const dot = b && b.querySelector(".an-dot");
    if (dot) dot.hidden = true;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, FIX[key]);
  await page.waitForTimeout(320);
}

/* Is this element actually the topmost thing at its own centre? The check the
   first orch17 probe lacked: the sheet modal covers the drawer, every bounds
   check still passes, and the screenshot shows no drawer. */
const HITTEST = (sel) => `(() => {
  const n = document.querySelector(${JSON.stringify(sel)});
  if (!n) return { found:false };
  const r = n.getBoundingClientRect();
  if (r.width < 2 || r.height < 2) return { found:true, w:r.width, h:r.height, occluded:true, why:'zero-area' };
  const cx = r.left + r.width/2, cy = r.top + r.height/2;
  const top = document.elementFromPoint(cx, cy);
  const occluded = !(n === top || n.contains(top) || top.contains(n));
  return { found:true, w:Math.round(r.width), h:Math.round(r.height),
           x:Math.round(r.left), y:Math.round(r.top),
           inViewport: r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0,
           topTag: top ? (top.tagName + (top.className ? '.' + String(top.className).split(' ')[0] : '')) : null,
           occluded };
})()`;

/* The journal as the USER sees it. module.journal() is the array; this looks for
   the rendered surface. ui/js/analyst.js:879-889 renders the last three entries
   inside the Health block under .an-hj ("last journal entries (append-only)"),
   so that is the surface whose placement matters. */
const JOURNAL_SURFACE = `(() => {
  const cands = ['.an-hj','[data-role="analyst-journal"]','.an-journal','[data-role="journal"]','#an-journal'];
  for (const s of cands) { const n = document.querySelector(s); if (n) return { sel:s, text:(n.innerText||'').slice(0,400) }; }
  const any = Array.from(document.querySelectorAll('[data-role]')).map(n => n.getAttribute('data-role'));
  return { sel:null, roles: any };
})()`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const ce = []; page.on("console", (m) => { if (m.type() === "error") ce.push(m.text().slice(0, 200)); });
  const pe = []; page.on("pageerror", (e) => pe.push(String(e).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(1500);

  /* ── 1. Health block, on the page, visible, uncrowded ───────────────────── */
  await inject(page, "ready");
  const healthHit = await page.evaluate(HITTEST('[data-role="analyst-health"]'));
  ck("Health block exists", healthHit.found, JSON.stringify(healthHit));
  ck("Health block has real area", healthHit.found && healthHit.w > 40 && healthHit.h > 20, JSON.stringify(healthHit));
  ck("Health block is the top element at its own centre", healthHit.occluded === false, "top=" + healthHit.topTag);
  const healthText = await page.evaluate(`(() => { const n = document.querySelector('[data-role="analyst-health"]');
     return n ? (n.innerText || n.textContent || '') : ''; })()`);
  ck("Health names model, spend and refusals in visible text",
     /model:/.test(healthText) && /spend:/.test(healthText) && /spend cap/.test(healthText),
     healthText.replace(/\s+/g, " ").slice(0, 200));
  ck("Health never prints a bare 0 for spend", !/spend:\s*₹?0\s*($|\n)/.test(healthText), healthText.replace(/\s+/g, " ").slice(0, 160));
  if (healthHit.found && healthHit.h > 20) {
    const el = await page.$( '[data-role="analyst-health"]' );
    await el.screenshot({ path: path.join(OUT, "s70_health_block_1600.png") });
  }
  await page.screenshot({ path: path.join(OUT, "s70_page_health_1600.png") });

  /* ── 2. Journal: accept a real proposal, then find the rendered surface ── */
  await inject(page, "ready");
  const before = await page.evaluate(() => window.SatMapsAnalyst.journal().length);
  const clicked = await page.evaluate(() => {
    const b = document.querySelector('[data-role="analyst-drawer-row"] button, .an-acts button, .an-card button');
    if (!b) return null;
    const label = (b.textContent || "").trim();
    b.click();
    return label;
  });
  await page.waitForTimeout(400);
  const after = await page.evaluate(() => window.SatMapsAnalyst.journal().length);
  ck("an accept/dismiss action appends one journal row", after === before + 1, "before=" + before + " after=" + after + " clicked=" + clicked);
  const jrow = await page.evaluate(() => { const j = window.SatMapsAnalyst.journal(); return j[j.length - 1] || null; });
  ck("journal row is consent, not an order",
     !!jrow && jrow.is_fill === false && jrow.is_order === false && jrow.arms_alert === false,
     jrow ? JSON.stringify({ consent: jrow.consent, is_fill: jrow.is_fill, is_order: jrow.is_order, arms_alert: jrow.arms_alert }) : "no row");

  const jSurf = await page.evaluate(JOURNAL_SURFACE);
  report.journalSurface = jSurf;
  ck("a RENDERED journal surface exists (placement, not just the array)",
     !!jSurf.sel, jSurf.sel ? jSurf.sel : "no rendered journal element; data-roles=" + JSON.stringify(jSurf.roles));
  if (jSurf.sel) {
    const jHit = await page.evaluate(HITTEST(jSurf.sel));
    ck("the journal surface is visible and not covered", jHit.occluded === false && jHit.inViewport === true, JSON.stringify(jHit));
    await page.screenshot({ path: path.join(OUT, "s70_journal_1600.png") });
    const el = await page.$(jSurf.sel);
    if (el) await el.screenshot({ path: path.join(OUT, "s70_journal_surface_1600.png") });
  }

  report.consoleErrors = ce; report.pageErrors = pe;
  ck("no console errors", ce.length === 0, ce.join(" | ").slice(0, 200));
  ck("no page errors", pe.length === 0, pe.join(" | ").slice(0, 200));

  report.pass = pass; report.fail = fail;
  fs.writeFileSync(path.join(OUT, "s70_health_journal_report.json"), JSON.stringify(report, null, 1));
  console.log("\ns70 health+journal evidence: " + pass + " pass / " + fail + " fail  -> " + path.relative(REPO, OUT));
  await browser.close();
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error("PROBE ERROR", e); process.exit(3); });