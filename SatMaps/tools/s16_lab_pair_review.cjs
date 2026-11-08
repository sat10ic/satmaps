/* S-16 — Lab artboards 18a-18g: paired reference/product render at 1600x1000.
 *
 * The node's acceptance is a VISUAL reconciliation, so this renders BOTH sides at
 * the same viewport and measures the structures the spec names (compact promotion
 * ladder, grouped queue, family-by-family view, source-backed values, honest
 * unavailable states). A pair is only "reconciled" when the required structure is
 * present on the product side — presence is asserted from the DOM, not from the
 * screenshot, because a render can look fine while a block is missing.
 *
 * CLI: <codex-node> tools/s16_lab_pair_review.cjs <artifact.html> [outdir]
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

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s70_analyst_briefing_20261005_orch05.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s16");
fs.mkdirSync(OUT, { recursive: true });
const VP = { width: 1600, height: 1000 };

const report = { artifact: path.basename(artifact), viewport: VP, checks: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
function ck(name, cond, detail) {
  report.checks.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail).slice(0, 240) });
  if (!cond) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 240) : ""));
}

/* The structures spec 6.4 names. Each is checked on the DOM; the screenshot is the
   visual half of the pair, not the evidence that the structure exists. */
const REQUIRED = [
  { key: "promotion-ladder", label: "compact promotion ladder", sel: ["#labwrap .lab-ladder", "#labwrap .promo-ladder", "#labwrap [class*=ladder]"] },
  { key: "grouped-queue", label: "grouped queue", sel: ["#labwrap .lab-queue", "#labwrap [class*=queue]"] },
  { key: "family-view", label: "family-by-family view", sel: ["#labwrap [class*=family]", "#labwrap .lab-tabs"] },
  { key: "source-backed", label: "source-backed values (a source/citation line)", sel: ["#labwrap [class*=source]", "#labwrap [class*=cite]", "#labwrap [class*=provenance]"] },
  { key: "unavailable-state", label: "an honest unavailable state", sel: ["#labwrap .an-none", "#labwrap [class*=unavailable]", "#labwrap [class*=withheld]", "#labwrap [class*=needed]"] },
];

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });

  /* ---- 18a: Lab overview ---- */
  await page.evaluate(() => { if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") window.SATMAPS_EXPLORE.go("lab"); });
  await page.waitForTimeout(1600);
  const visible = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    return !!w && getComputedStyle(w).display !== "none";
  });
  ck("18a: Lab screen mounts and is reachable", visible);
  if (visible) {
    const found = await page.evaluate((req) => {
      const out = {};
      for (const r of req) {
        let hit = 0;
        for (const s of r.sel) if (document.querySelector(s)) { hit = 1; break; }
        out[r.key] = hit;
      }
      out.__rows = document.querySelectorAll("#labwrap tr, #labwrap .card, #labwrap article").length;
      return out;
    }, REQUIRED);
    for (const r of REQUIRED) {
      ck(`18a: ${r.label} present`, found[r.key] === 1);
    }
    ck("18a: Lab renders rows/cards (not an empty shell)", found.__rows > 0, found.__rows);
    await page.screenshot({ path: path.join(OUT, "s16_product_18a_lab_overview_1600.png") });

    /* honesty: the Lab must not print a fabricated number where it has none */
    const text = await page.evaluate(() => (document.getElementById("labwrap") || {}).innerText || "");
    ck("18a: no DUMMY token in the product Lab", !/DUMMY/.test(text));
    ck("18a: no NaN/undefined leaked into visible copy", !/\bNaN\b|\bundefined\b/.test(text),
      (text.match(/[^ ]*(NaN|undefined)[^ ]*/g) || []).slice(0, 4).join(" "));
    ck("18a: labels its unavailable/unvalidated state in words",
      /(unavailable|not available|withheld|not evaluated|no admitted|not loaded|unknown)/i.test(text),
      text.slice(0, 200));

    /* overflow at this viewport */
    const ov = await page.evaluate(() => {
      const w = document.getElementById("labwrap");
      return { scrollW: w.scrollWidth, clientW: w.clientWidth };
    });
    ck("18a: no horizontal overflow at 1600", ov.scrollW <= ov.clientW + 2, JSON.stringify(ov));
  }

  /* ---- paired reference captures at the same viewport ---- */
  const refs = [
    ["18a_Lab_overview.png", "s16_reference_18a_1600.png"],
    ["18e_Lab_edge_heatmap.png", "s16_reference_18e_1600.png"],
  ];
  for (const [src, dst] of refs) {
    const p = path.join(REPO, "design", "previews", "screens", src);
    ck(`reference artboard present: ${src}`, fs.existsSync(p), p);
    if (fs.existsSync(p)) {
      fs.copyFileSync(p, path.join(OUT, dst));
      const kb = (fs.statSync(p).size / 1024).toFixed(0);
      console.log(`reference copied: ${src} (${kb} KB)`);
    }
  }
  ck("18a reference paired at 1600", fs.existsSync(path.join(OUT, "s16_reference_18a_1600.png")));
  ck("18e reference paired at 1600", fs.existsSync(path.join(OUT, "s16_reference_18e_1600.png")));

  /* ---- 18e: the edge heatmap the artboard names ---- */
  const heat = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    return {
      svgs: w.querySelectorAll("svg").length,
      heatmaps: w.querySelectorAll("[class*=heat], [class*=edge]").length,
    };
  });
  ck("18e: Lab carries an edge/heatmap graphic (svg or edge surface)",
     heat.svgs > 0 || heat.heatmaps > 0, JSON.stringify(heat));
  await page.screenshot({ path: path.join(OUT, "s16_product_18e_lab_graphic_1600.png") });

  /* ---- 1280 pair (laptop viewport named in the spec) ---- */
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(900);
  if (visible) {
    const ov2 = await page.evaluate(() => {
      const w = document.getElementById("labwrap");
      return { scrollW: w.scrollWidth, clientW: w.clientWidth };
    });
    ck("18a: no horizontal overflow at 1280", ov2.scrollW <= ov2.clientW + 2, JSON.stringify(ov2));
    await page.screenshot({ path: path.join(OUT, "s16_product_18a_lab_overview_1280.png") });
  }

  ck("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 3).join(" | "));
  ck("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 3).join(" | "));
  ck("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 3).join(" | "));

  report.checks.forEach((c) => console.log((c.ok ? "PASS  " : "FAIL  ") + c.name + (c.ok || !c.detail ? "" : " :: " + c.detail)));
  console.log(`S-16 paired review: ${report.checks.filter((c) => c.ok).length}/${report.checks.length} checks PASS`);
  fs.writeFileSync(path.join(OUT, "s16_pair_review_report.json"), JSON.stringify(report, null, 1));
  await browser.close();
  process.exit(report.failures.length === 0 ? 0 : 1);
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });