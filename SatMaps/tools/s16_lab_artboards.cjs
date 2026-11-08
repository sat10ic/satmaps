/* S-16 (part 2) — pair artboards 18b, 18c, 18d, 18f, 18g.
 *
 * 18a (overview) + 18e (edge heatmap) are covered by s16_lab_pair_review.cjs.
 * This covers the remaining named artboards: each is paired (reference copied at
 * the same viewport) and its PRODUCT-side counterpart is located and reported, so
 * "which artboard has no product surface yet" is answered by evidence rather than
 * assumption.
 *
 * CLI: <codex-node> tools/s16_lab_artboards.cjs <artifact.html> [outdir]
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

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s70_analyst_briefing_20261005_orch06.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s16");
fs.mkdirSync(OUT, { recursive: true });
const VP = { width: 1600, height: 1000 };

/* The Lab's OWN contract is the stable handle: addArtboard() stamps every
   artboard with data-lab-artboard="18x" and id="lab-v1-artboard-18x" (lab.js).
   Probing guessed class names was WRONG and reported four surfaces that exist as
   design-only — the real contract below finds them by their artboard id. */
const ARTBOARDS = [
  { id: "18b", file: "18b_Lab_row_result.png", what: "a row's measured result" },
  { id: "18c", file: "18c_Lab_policy_compare.png", what: "policy comparison" },
  { id: "18d", file: "18d_Lab_overlay_compare.png", what: "overlay comparison" },
  { id: "18e", file: "18e_Lab_edge_heatmap.png", what: "edge heatmap" },
  { id: "18f", file: "18f_Lab_shadow_gallery.png", what: "shadow gallery" },
  { id: "18g", file: "18g_Lab_ledger_timeline.png", what: "ledger timeline" },
];

const report = { artifact: path.basename(artifact), viewport: VP, artboards: [], failures: [], consoleErrors: [] };
function ck(name, cond, detail) {
  report.artboards.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail).slice(0, 200) });
  if (!cond) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 200) : ""));
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });
  await page.evaluate(() => { if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") window.SATMAPS_EXPLORE.go("lab"); });
  await page.waitForTimeout(1600);

  const labText = await page.evaluate(() => (document.getElementById("labwrap") || {}).innerText || "");

  for (const ab of ARTBOARDS) {
    const src = path.join(REPO, "design", "previews", "screens", ab.file);
    const present = fs.existsSync(src);
    ck(`${ab.id}: reference artboard on disk`, present, src);
    if (present) {
      fs.copyFileSync(src, path.join(OUT, `s16_reference_${ab.id}_1600.png`));
      ck(`${ab.id}: reference paired at 1600`, fs.existsSync(path.join(OUT, `s16_reference_${ab.id}_1600.png`)));
    }
    const hit = await page.evaluate((id) => {
      const w = document.getElementById("labwrap");
      if (!w) return null;
      const byData = w.querySelector('[data-lab-artboard="' + id + '"]');
      const byId = w.querySelector("#lab-v1-artboard-" + id);
      const node = byData || byId;
      if (!node) return null;
      const r = node.getBoundingClientRect();
      const txt = (node.textContent || "").replace(/\s+/g, " ").trim();
      return { id: id, w: Math.round(r.width), h: Math.round(r.height), chars: txt.length, head: txt.slice(0, 90) };
    }, ab.id).catch(() => null);
    ck(`${ab.id}: product artboard present (${ab.what})`, !!hit, hit ? "" : "no [data-lab-artboard=" + ab.id + "] in #labwrap");
    if (hit) {
      ck(`${ab.id}: artboard renders with content`, hit.chars > 40, JSON.stringify(hit).slice(0, 180));
      ck(`${ab.id}: artboard has real size`, hit.w > 40 && hit.h > 20, JSON.stringify(hit).slice(0, 140));
      ck(`${ab.id}: artboard states its own honesty status`,
        /(unverified|not verified|unavailable|not evaluated|no admitted|pending|not attached|rejected|insufficient)/i.test(hit.head + " "),
        hit.head);
    }
  }

  /* whole-Lab honesty + overflow, the two things the audit cares about most */
  ck("Lab prints no DUMMY token", !/DUMMY/.test(labText));
  ck("Lab prints no NaN/undefined", !/\bNaN\b|\bundefined\b/.test(labText),
    (labText.match(/[^ ]*(NaN|undefined)[^ ]*/g) || []).slice(0, 3).join(" "));
  const ov = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    return { sw: w.scrollWidth, cw: w.clientWidth };
  });
  ck("Lab has no horizontal overflow at 1600", ov.sw <= ov.cw + 2, JSON.stringify(ov));
  await page.screenshot({ path: path.join(OUT, "s16_product_lab_full_1600.png") });

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(800);
  const ov2 = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    return { sw: w.scrollWidth, cw: w.clientWidth };
  });
  ck("Lab has no horizontal overflow at 1280", ov2.sw <= ov2.cw + 2, JSON.stringify(ov2));
  await page.screenshot({ path: path.join(OUT, "s16_product_lab_full_1280.png") });

  report.artboards.forEach((c) => console.log((c.ok ? "PASS  " : "FAIL  ") + c.name + (c.ok || !c.detail ? "" : " :: " + c.detail)));
  console.log(`S-16 artboard pairing: ${report.artboards.filter((c) => c.ok).length}/${report.artboards.length} checks PASS`);
  fs.writeFileSync(path.join(OUT, "s16_artboards_report.json"), JSON.stringify(report, null, 1));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });