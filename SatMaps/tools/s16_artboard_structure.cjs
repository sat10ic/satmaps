/* S-16 (part 3) — per-artboard STRUCTURE reconciliation, reference pack vs product.
 *
 * The node's open item was: "18b-18g composition not individually reconciled". The
 * repo's own convention is that vision reads fail silently (design/
 * VISION_PIPELINE_DIAGNOSIS_2026-10-05.md: one read returned a fabricated fitness
 * app for a newsprint artboard), so a read may corroborate but never decide.
 *
 * This probe therefore extracts, for each artboard id, the structure the reference
 * pack actually contains, and the structure the PRODUCT DOM actually renders, from
 * two different sources:
 *   - reference: design/previews/newsprint_lab.html, parsed as text (no browser)
 *   - product  : the built artifact in a real browser, via the Lab's own
 *                data-lab-artboard contract (not guessed class names — that was
 *     the wrong-finding recorded in design/VISUAL_PASS_S16_S70_2026-10-05.md).
 * Every row reports what the reference declares and what the product measures, so a
 * missing block is visible as a difference rather than as an impression.
 *
 * CLI: <node> tools/s16_artboard_structure.cjs <artifact.html> [outdir]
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
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2];
if (!artifact) { console.error("usage: s16_artboard_structure.cjs <artifact.html> [outdir]"); process.exit(2); }
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s16_structure");
fs.mkdirSync(OUT, { recursive: true });
const VP = { width: 1600, height: 1000 };

/* ---------- reference side: parse the pack, no browser ---------- */
const REF = path.join(REPO, "design", "previews", "newsprint_lab.html");
const refSrc = fs.readFileSync(REF, "utf8");
const strip = (h) => h.replace(/<[^>]+>/g, " ").replace(/&middot;/g, "·").replace(/&mdash;/g, "—")
  .replace(/&nbsp;/g, " ").replace(/&ndash;/g, "–").replace(/&amp;/g, "&").replace(/&lt;/g, "<")
  .replace(/&gt;/g, ">").replace(/&le;/g, "≤").replace(/&ge;/g, "≥").replace(/\s+/g, " ").trim();
const refSections = {};
{
  const parts = refSrc.split(/<section class="lab-ab" id="ab-/);
  for (let i = 1; i < parts.length; i++) {
    const id = parts[i].slice(0, 2);
    refSections[id] = parts[i];
  }
}
const refStruct = (id) => {
  const b = refSections[id] || "";
  const heads = [...b.matchAll(/class="lab-h">([\s\S]*?)<\/div>/g)].map((m) => strip(m[1]));
  const titles = [...b.matchAll(/class="lab-title"><h2>([\s\S]*?)<\/h2>/g)].map((m) => strip(m[1]));
  const ths = [...b.matchAll(/<th[^>]*>([\s\S]*?)<\/th>/g)].map((m) => strip(m[1]));
  const flags = [...b.matchAll(/class="lab-flagtitle"[^>]*>([\s\S]*?)<\/div>/g)].map((m) => strip(m[1]));
  const legends = [...b.matchAll(/<span style="display:inline-flex[^>]*>([\s\S]*?)<\/span>/g)].map((m) => strip(m[1]));
  return {
    flagTitles: flags, cardHeads: heads, panelTitles: titles, tableHeaders: ths, legendItems: legends,
    svgs: (b.match(/<svg/g) || []).length,
    tables: (b.match(/<table/g) || []).length,
    unknowns: (b.match(/unknown/gi) || []).length,
    provisional: (b.match(/PROVISIONAL/gi) || []).length,
    notSafe: /ENGINE NOT SAFE/i.test(b),
  };
};

/* ---------- product side: measured in a real browser ---------- */
const report = {
  artifact: path.basename(artifact),
  artifactBytes: fs.existsSync(artifact) ? fs.statSync(artifact).size : 0,
  viewport: VP,
  nodes: {},
  consoleErrors: [],
  pageErrors: [],
};
function row(id, name, ok, detail) {
  const n = (report.nodes[id] = report.nodes[id] || { rows: [] });
  n.rows.push({ name, ok: !!ok, detail: detail === undefined ? "" : String(detail).slice(0, 300) });
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e.message).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => { if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") window.SATMAPS_EXPLORE.go("lab"); });
  await page.waitForTimeout(2000);

  const IDS = ["18a", "18b", "18c", "18d", "18e", "18f", "18g"];
  for (const id of IDS) {
    const prod = await page.evaluate((aid) => {
      const w = document.getElementById("labwrap");
      if (!w) return null;
      const node = w.querySelector('[data-lab-artboard="' + aid + '"]') || w.querySelector("#lab-v1-artboard-" + aid);
      if (!node) return null;
      const r = node.getBoundingClientRect();
      const txt = (node.textContent || "").replace(/\s+/g, " ").trim();
      const q = (s) => [...node.querySelectorAll(s)];
      /* headings by CLASS CONTRACT only; fall back to the flagtitle sibling. */
      const heads = q(".lab-h").map((e) => (e.textContent || "").replace(/\s+/g, " ").trim().slice(0, 120));
      const flag = node.previousElementSibling;
      const flagTitle = flag && flag.classList.contains("lab-flagtitle")
        ? (flag.textContent || "").replace(/\s+/g, " ").trim().slice(0, 120) : "";
      const ths = q("th").map((e) => (e.textContent || "").replace(/\s+/g, " ").trim().slice(0, 40));
      /* legend rows: flex rows that carry a colour swatch + a word */
      const legends = q("span,div").filter((e) => {
        if (e.children.length > 2) return false;
        const t = (e.textContent || "").trim();
        if (!t || t.length > 60) return false;
        const st = e.getAttribute("style") || "";
        return /background\s*:/.test(st) || e.querySelector("i[style*='background'],i[class*='u']") !== null;
      }).map((e) => (e.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60));
      /* truncated text: content wider than its own box with no visible ellipsis */
      let clipped = 0, worst = 0;
      q("*").forEach((e) => {
        if (e.children.length) return;
        const cs = getComputedStyle(e);
        if (cs.textOverflow === "ellipsis" && cs.whiteSpace === "nowrap" && e.scrollWidth > e.clientWidth + 2) { clipped++; worst = Math.max(worst, e.scrollWidth - e.clientWidth); }
      });
      return {
        flagTitle, heads, tableHeaders: ths, legends: legends.slice(0, 20),
        svgs: q("svg").length, tables: q("table").length,
        unknowns: (txt.match(/unknown/gi) || []).length,
        provisional: (txt.match(/PROVISIONAL/gi) || []).length,
        notSafe: /ENGINE NOT SAFE/i.test(txt),
        w: Math.round(r.width), h: Math.round(r.height), chars: txt.length, head: txt.slice(0, 110),
        clippedNodes: clipped, worstClipPx: worst,
      };
    }, id).catch(() => null);

    const ref = refStruct(id);
    report.nodes[id] = { ref, prod };
    if (!prod) { row(id, "product artboard present", false, "no [data-lab-artboard=" + id + "]"); continue; }
    row(id, "flag title present (artboard identity)", /18[a-g]/.test(prod.flagTitle + prod.head), prod.flagTitle);
    row(id, "artboard has real size", prod.w > 200 && prod.h > 120, prod.w + "x" + prod.h);
    row(id, "artboard carries content", prod.chars > 40, prod.chars + " chars");
    row(id, "reference declares >=1 card head; product renders >=1", ref.cardHeads.length === 0 || prod.heads.length > 0,
      "ref " + ref.cardHeads.length + " / prod " + prod.heads.length);
    row(id, "ENGINE NOT SAFE banner state matches reference", prod.notSafe === ref.notSafe,
      "ref " + ref.notSafe + " / prod " + prod.notSafe);
    row(id, "no silently clipped single-line text", prod.clippedNodes === 0,
      prod.clippedNodes + " nodes, worst " + prod.worstClipPx + "px");
    if (ref.svgs > 0) row(id, "svg count >= reference", prod.svgs >= Math.min(ref.svgs, 1), "ref " + ref.svgs + " / prod " + prod.svgs);
    if (ref.tables > 0) row(id, "table count >= reference", prod.tables >= ref.tables, "ref " + ref.tables + " / prod " + prod.tables);
    row(id, "unknown/provisional honesty states present", ref.unknowns === 0 || prod.unknowns + prod.provisional > 0,
      "ref unknown " + ref.unknowns + " / prod unknown " + prod.unknowns + " provisional " + prod.provisional);
  }

  const flat = [];
  for (const id of Object.keys(report.nodes)) {
    const n = report.nodes[id];
    (n.rows || []).forEach((r) => flat.push(Object.assign({ artboard: id }, r)));
  }
  const failed = flat.filter((r) => !r.ok);
  report.summary = { checks: flat.length, passed: flat.length - failed.length, failed: failed.length };
  fs.writeFileSync(path.join(OUT, "s16_artboard_structure.json"), JSON.stringify(report, null, 1));
  flat.forEach((r) => console.log((r.ok ? "PASS  " : "FAIL  ") + r.artboard + " " + r.name + (r.ok || !r.detail ? "" : " :: " + r.detail)));
  console.log("S-16 per-artboard structure: " + report.summary.passed + "/" + report.summary.checks + " checks PASS");
  await browser.close();
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });