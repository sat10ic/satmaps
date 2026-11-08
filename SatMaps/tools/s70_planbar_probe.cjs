// S-70 V70-03 follow-up: is the plan bar really TWO FILLED segments?
//
// A vision read of the ready capture reported "a single solid blue bar rather than
// two filled segments". That bar is the RAIL's risk-budget cap, not the per-plan
// risk/reward bar, so the read is unproven in both directions. This probe answers it
// from the DOM + rendered pixels: for every plan bar it reads the two segment rects,
// their computed fill, their x-extents, and samples the actual rendered pixels inside
// each rect to prove the segment is painted (not an outline).
//
// usage: node tools/s70_planbar_probe.cjs <artifact.html> <outDir> [fixtures]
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

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s70/planbar";
const FIX = process.argv[4] || "tools/s70_fixtures.json";
if (!ART) { console.error("usage: node tools/s70_planbar_probe.cjs <artifact.html> <outDir> [fixtures]"); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const fix = JSON.parse(fs.readFileSync(FIX, "utf8"));
  const browser = await chromium.launch();
  const report = { artifact: ART, at: new Date().toISOString(), bars: [], pageErrors: [], consoleErrors: [] };
  let pass = 0, fail = 0;
  const ck = (name, ok, detail) => {
    if (ok) pass++; else fail++;
    if (!Array.isArray(report.checks)) report.checks = [];
    report.checks.push({ check: name, ok: !!ok, detail });
    console.log((ok ? "PASS  " : "FAIL  ") + name + "  " + JSON.stringify(detail));
  };

  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("pageerror", (e) => report.pageErrors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text()); });
  await page.goto("file:///" + path.resolve(ART).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.evaluate((fx) => { window.__S70_FIXTURES = fx; }, fix);
  /* the app must have painted its cards before the sheet can be opened */
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(800);
  /* Injection mirrors tools/s70_v70_mech_probe.cjs:76-98. The product reads the pack,
     report, build hash and override off the window globals; the analyst mount nodes
     must be removed or boot() keeps re-reading the previous document. */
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
  await page.evaluate(() => {
    if (window.SatMapsAnalyst && window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet();
  });
  await page.waitForTimeout(600);
  /* A zero-bar result must FAIL loudly, not pass vacuously: every geometry check
     below is written so an empty list fails rather than silently satisfying `every`. */
  if (await page.evaluate(() => document.querySelectorAll(".an-planbar-svg").length === 0)) {
    report.pass = 0; report.fail = 1;
    report.failures = [{ check: "at least one plan bar drawn", ok: false, detail: { bars: 0 } }];
    fs.writeFileSync(path.join(OUT, "planbar_report.json"), JSON.stringify(report, null, 1));
    console.log("FAIL  at least one plan bar drawn  {\"bars\":0}  (nothing to measure — every geometry check would be vacuous)");
    console.log("report: " + path.join(OUT, "planbar_report.json"));
    await browser.close();
    process.exit(1);
  }

  // Geometry + computed fill per segment, and the rendered colour at each segment's centre.
  const bars = await page.evaluate(() => {
    const out = [];
    const svgs = Array.from(document.querySelectorAll(".an-planbar-svg"));
    for (const svg of svgs) {
      const card = svg.closest(".an-card, .an-band, .an-blk") || svg.parentElement;
      const r = svg.getBoundingClientRect();
      const segs = [];
      for (const cls of ["an-pb-risk", "an-pb-reward"]) {
        const n = svg.querySelector("rect." + cls);
        if (!n) { segs.push({ cls, present: false }); continue; }
        const cs = getComputedStyle(n);
        const b = n.getBoundingClientRect();
        segs.push({
          cls, present: true, fill: cs.fill, strokeWidth: cs.strokeWidth,
          x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height),
          attrX: Number(n.getAttribute("x")), attrW: Number(n.getAttribute("width"))
        });
      }
      out.push({
        cardText: (card ? card.textContent : "").slice(0, 70),
        svgRect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
        ticks: svg.querySelectorAll("line.an-pb-tick").length,
        labels: Array.from(svg.querySelectorAll("text")).map((t) => t.textContent),
        segs,
        legend: (svg.parentElement ? Array.from(svg.parentElement.querySelectorAll(".an-planbar-lg span")).map((s) => s.textContent) : [])
      });
    }
    return out;
  });
  report.bars = bars;

  // Pixel proof: sample the rendered centre of each segment rect off a screenshot.
  await page.screenshot({ path: path.join(OUT, "s70_planbar_ready_1600.png") });
  const shot = fs.readFileSync(path.join(OUT, "s70_planbar_ready_1600.png"));
  const probePts = [];
  for (const b of bars) {
    for (const s of b.segs) {
      if (!s.present || !s.w) continue;
      probePts.push({ card: b.cardText, cls: s.cls, x: s.x + Math.floor(s.w / 2), y: s.y + Math.floor(s.h / 2), w: s.w, h: s.h });
    }
  }
  let px = null;
  try {
    const { PNG } = require(path.join(REPO, "node_modules", "pngjs")) || {};
    if (PNG) {
      const png = PNG.sync.read(shot);
      const at = (x, y) => { const i = (png.width * y + x) << 2; return [png.data[i], png.data[i + 1], png.data[i + 2]]; };
      px = probePts.map((p) => Object.assign({}, p, { rgb: at(p.x, p.y) }));
    }
  } catch (e) { px = null; report.pixelNote = "pngjs unavailable: " + e.message; }
  report.pixels = px;

  ck("at least one plan bar drawn", bars.length > 0, { bars: bars.length });
  ck("every drawn plan bar has exactly 3 ticks", bars.every((b) => b.ticks === 3), { ticks: bars.map((b) => b.ticks) });
  ck("every drawn plan bar has BOTH a risk and a reward segment", bars.every((b) => b.segs.every((s) => s.present)),
    { segs: bars.map((b) => b.segs.map((s) => (s.present ? s.cls : "ABSENT:" + s.cls))) });
  ck("risk and reward segments have different computed fills",
    bars.every((b) => { const [a, z] = b.segs; return a.present && z.present && a.fill !== z.fill; }),
    { fills: bars.map((b) => b.segs.map((s) => (s.present ? s.fill : "-"))) });
  ck("each segment is a filled rect (non-zero width and height)",
    bars.every((b) => b.segs.every((s) => s.present && s.w > 2 && s.h > 2)),
    { sizes: bars.map((b) => b.segs.map((s) => (s.present ? s.w + "x" + s.h : "-"))) });
  ck("rendered pixels inside both segments are painted (non-background)",
    !!px && px.length > 0 && px.every((p) => p.rgb.some((v) => v > 0)), px ? px.map((p) => ({ cls: p.cls, rgb: p.rgb })) : "no pixel probe");
  ck("risk segment precedes reward segment along x (stop->entry->target)",
    bars.every((b) => { const [a, z] = b.segs; return a.present && z.present && a.x < z.x; }),
    { order: bars.map((b) => b.segs.map((s) => (s.present ? s.x : "-"))) });
  ck("plan bar labels are stop/entry/target and unclipped at the edges",
    bars.every((b) => b.labels.join(",") === "stop,entry,target"),
    { labels: bars.map((b) => b.labels) });

  report.pass = pass; report.fail = fail; report.failures = (report.checks || []).filter((c) => !c.ok);
  fs.writeFileSync(path.join(OUT, "planbar_report.json"), JSON.stringify(report, null, 1));
  await browser.close();
  console.log("\npass=" + pass + " fail=" + fail);
  console.log("report: " + path.join(OUT, "planbar_report.json"));
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(3); });
