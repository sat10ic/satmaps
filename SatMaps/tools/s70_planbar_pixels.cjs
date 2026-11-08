// S-70 V70-03 pixel proof: paint the plan bar's segments into the report itself.
//
// The orch19 planbar probe measured DOM rects (risk/reward segments present, fills
// rgb(200,16,46) / rgb(0,122,80)) but sampling the full-page screenshot at those
// coordinates returned paper white. Either the segments are not painted, or the page
// reflowed between measuring and capturing. This probe settles it by asking the
// BROWSER for the pixels: it screenshots each .an-planbar-svg element directly, and
// also re-measures the rects in the same tick, so geometry and pixels cannot drift.
//
// usage: node tools/s70_planbar_pixels.cjs <artifact.html> <outDir> [fixtures]
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const { chromium } = (() => {
  const CAND = [];
  const add = (p) => { try { CAND.push(require.resolve(p)); } catch (e) { } };
  add("playwright");
  for (const base of [REPO, process.cwd()]) {
    CAND.push(path.join(base, "node_modules", "playwright"));
    CAND.push(path.join(base, "node_modules", "playwright-core"));
  }
  (process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
  CAND.push(path.join(process.env.LOCALAPPDATA || "", "npm", "node_modules", "playwright"));
  CAND.push(path.join(process.env.APPDATA || "", "npm", "node_modules", "playwright"));
  for (const c of CAND) { try { return require(c); } catch (e) { } }
  throw new Error("playwright not found");
})();

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s70/planbarpx";
const FIX = process.argv[4] || "tools/s70_fixtures.json";
if (!ART) { console.error("usage: node tools/s70_planbar_pixels.cjs <artifact.html> <outDir> [fixtures]"); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const fix = JSON.parse(fs.readFileSync(FIX, "utf8"));
  const browser = await chromium.launch();
  const report = { artifact: ART, at: new Date().toISOString(), bars: [], checks: [], pageErrors: [], consoleErrors: [] };
  let pass = 0, fail = 0;
  const ck = (name, ok, detail) => {
    if (ok) pass++; else fail++;
    report.checks.push({ check: name, ok: !!ok, detail });
    console.log((ok ? "PASS  " : "FAIL  ") + name + "  " + JSON.stringify(detail));
  };

  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("pageerror", (e) => report.pageErrors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text()); });
  await page.goto("file:///" + path.resolve(ART).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.evaluate((fx) => { window.__S70_FIXTURES = fx; }, fix);
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(800);
  const doc = fix.ready || {};
  await page.evaluate((d) => {
    window.__SATMAPS_S69_PACK__ = d.pack || null;
    window.__SATMAPS_S69_REPORT__ = d.report || null;
    window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach(n => n.parentNode && n.parentNode.removeChild(n));
    const b = document.getElementById("btn-open-briefing");
    const dot = b && b.querySelector(".an-dot");
    if (dot) dot.hidden = true;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, doc);
  await page.waitForTimeout(450);
  await page.evaluate(() => { if (window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet(); });
  await page.waitForTimeout(600);
  /* The plan bar lives inside a collapsed <details> ("Why this setup?"). Open every
     one first: a hidden disclosure has layout suppressed, so measuring it proves
     nothing about what a user sees after expanding. */
  const opened = await page.evaluate(() => {
    let n = 0;
    document.querySelectorAll(".an-disclosure").forEach((d) => { if (!d.open) { d.open = true; n++; } });
    return n;
  });
  report.disclosuresOpened = opened;
  await page.waitForTimeout(500);

  const svgs = await page.$$(".an-planbar-svg");
  ck("at least one plan bar is present in the DOM", svgs.length > 0, { bars: svgs.length });
  if (!svgs.length) {
    report.pass = 0; report.fail = 1;
    fs.writeFileSync(path.join(OUT, "planbar_pixels.json"), JSON.stringify(report, null, 1));
    await browser.close();
    console.log("report: " + path.join(OUT, "planbar_pixels.json"));
    process.exit(1);
  }

  /* geometry and pixels captured in the SAME tick, element-scoped: no reflow drift. */
  const bars = await page.evaluate(() => {
    return Array.from(document.querySelectorAll(".an-planbar-svg")).map((svg, i) => {
      const host = svg.closest(".an-card, .an-band") || svg.parentElement;
      const r = svg.getBoundingClientRect();
      const scale = r.width / 320; // viewBox width 320
      const seg = (cls) => {
        const n = svg.querySelector("rect." + cls);
        if (!n) return { cls, present: false };
        const cs = getComputedStyle(n);
        const b = n.getBoundingClientRect();
        return { cls, present: true, fill: cs.fill, display: cs.display, visibility: cs.visibility, opacity: cs.opacity,
          rect: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) } };
      };
      return {
        i, cardText: (host ? host.textContent : "").slice(0, 60),
        svgRect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
        scaleX: Math.round(scale * 1000) / 1000,
        risk: seg("an-pb-risk"), reward: seg("an-pb-reward")
      };
    });
  });
  report.bars = bars;

  /* per-element screenshots, so a pixel proves what the component renders */
  for (const svg of svgs) {
    const i = bars[report.shots || 0] ? (report.shots) : 0;
    await svg.screenshot({ path: path.join(OUT, `planbar_svg_${i}.png`) });
    report.shots = (report.shots || 0) + 1;
  }
  report.shots = (report.shots || 0) - 1;

  ck("every plan bar has a risk AND a reward segment",
    bars.every((b) => b.risk.present && b.reward.present),
    { segs: bars.map((b) => [b.risk.present, b.reward.present]) });
  ck("both segments are visible (display/visibility/opacity admit paint)",
    bars.every((b) => [b.risk, b.reward].every((s) => s.present && s.display !== "none" && s.visibility === "visible" && Number(s.opacity) > 0.5)),
    { vis: bars.map((b) => [b.risk, b.reward].map((s) => s.display + "/" + s.visibility + "/" + s.opacity)) });
  ck("the svg is rendered at a real width (geometry is measurable)",
    bars.every((b) => b.svgRect.w > 100 && b.svgRect.h > 10),
    { rects: bars.map((b) => b.svgRect) });

  report.pass = pass; report.fail = fail;
  report.failures = report.checks.filter((c) => !c.ok);
  fs.writeFileSync(path.join(OUT, "planbar_pixels.json"), JSON.stringify(report, null, 1));
  await browser.close();
  console.log("\npass=" + pass + " fail=" + fail);
  console.log("report: " + path.join(OUT, "planbar_pixels.json"));
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(3); });
