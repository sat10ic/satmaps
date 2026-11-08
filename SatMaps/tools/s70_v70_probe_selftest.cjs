/*
 * SELF-TEST for the V70-02 checks in tools/s70_v70_mech_probe.cjs.
 *
 * A test that has never failed has not been tested. The previous revision used
 * `equalHeightSpread >= 40` as a proxy for "no stretched card interiors", and it
 * failed CORRECTLY-BEHAVED markup while a genuine 300px auto-fill grid would
 * have satisfied it. Each check below is run four times on the same artifact:
 *
 *   control  - the shipped markup; every check must PASS
 *   grid     - the audit's defect re-injected (.an-cards -> auto-fill grid)
 *   clamp    - a card height-crop that silently hides the plan bar
 *   bleed    - rail copy pushed past the sheet's content box
 *
 * Each injected defect must turn exactly its own check red and leave the others
 * green. If a check stays green under its own defect, it is not a gate.
 *
 * CLI: <node> tools/s70_v70_probe_selftest.cjs <artifact.html> [outdir]
 */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const artifact = process.argv[2];
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "selftest");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

/* the SAME measurement block as the probe, kept verbatim in spirit. If the probe
   changes, this must change with it. */
const MEASURE = () => {
  const sheet = document.getElementById("analyst-sheet");
  if (!sheet) return null;
  const cards = [...sheet.querySelectorAll(".an-card")];
  const rail = sheet.querySelector(".an-rail");
  const main = cards.length ? cards[0].parentElement : null;
  const listCS = main ? getComputedStyle(main) : null;
  const clipped = cards.filter(c => {
    const own = getComputedStyle(c).maxHeight !== "none" || (c.scrollHeight - c.clientHeight) > 1;
    const deep = [...c.querySelectorAll("*")].some(e => {
      const s = getComputedStyle(e);
      const hides = s.overflow === "hidden" || s.overflowY === "hidden";
      const intentional = s.textOverflow === "ellipsis";
      return hides && !intentional && (e.scrollHeight - e.clientHeight) > 1;
    });
    return own || deep;
  }).map(c => ({ sym: (c.querySelector(".an-tick") || {}).textContent || "?", sh: c.scrollHeight, ch: c.clientHeight }));
  const sheetCS = getComputedStyle(sheet);
  const contentRight = sheet.clientWidth - parseFloat(sheetCS.paddingRight || 0);
  const railBleed = rail ? [...rail.querySelectorAll("*")]
    .map(e => ({ cls: String(e.className || e.tagName), over: Math.round(e.getBoundingClientRect().right - contentRight) }))
    .filter(x => x.over > 1) : [];
  const cr = cards.map(c => c.getBoundingClientRect());
  return {
    cards: cards.length,
    heights: cr.map(r => Math.round(r.height)),
    listDisplay: listCS ? listCS.display : null,
    listFlexDir: listCS ? listCS.flexDirection : null,
    clippedCards: clipped,
    railBleedWorst: railBleed.length ? Math.max(...railBleed.map(x => x.over)) : 0,
    railBleed: railBleed.slice(0, 4),
  };
};

const CHECKS = {
  "list is a flex COLUMN (not an auto-fill grid)": m => m.listDisplay === "flex" && m.listFlexDir === "column",
  "no card is height-constrained or clips its content": m => m.clippedCards.length === 0,
  "rail content stays inside the sheet content box": m => m.railBleedWorst <= 0,
};

/* each defect: [label, css to inject, check it must turn RED] */
const DEFECTS = [
  {
    label: "grid", mustBreak: "list is a flex COLUMN (not an auto-fill grid)",
    css: ".an-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:6px}" +
         ".an-card{height:300px}",
  },
  {
    label: "clamp", mustBreak: "no card is height-constrained or clips its content",
    css: ".an-card{max-height:96px;overflow:hidden}",
  },
  {
    label: "bleed", mustBreak: "rail content stays inside the sheet content box",
    /* A width-based injection is absorbed: .an-rail is a flex item whose parent
       clamps it, so flex:0 0 700px still measures 300px wide. The first attempt
       (width:calc(100% + 120px)) likewise never broke the check, which proved
       the INJECTION was weak, not the check. Displacing the box is what a real
       overflow does - measured worst overhang +153px. */
    css: ".an-rail{position:relative;left:300px}",
  },
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.evaluate((fx) => {
    window.__S70_FIXTURES = fx;
    window.__SATMAPS_S69_PACK__ = fx.ready.pack;
    window.__SATMAPS_S69_REPORT__ = fx.ready.report;
    window.__SATMAPS_BUILD_HASH__ = fx.ready.build_hash;
    window.__SATMAPS_S70_OVERRIDE__ = null;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, FIX);
  await page.waitForTimeout(600);
  await page.evaluate(() => window.SatMapsAnalyst.openSheet());
  await page.waitForTimeout(800);

  const results = { artifact, at: new Date().toISOString(), runs: [], verdict: "UNVERIFIED" };
  let problems = 0;

  const control = await page.evaluate(MEASURE);
  const controlOut = {};
  for (const [name, fn] of Object.entries(CHECKS)) {
    const ok = !!fn(control);
    controlOut[name] = ok;
    console.log(`${ok ? "✔" : "✘"} CONTROL  ${name}  ${JSON.stringify(control)}`);
    if (!ok) problems++;
  }
  results.runs.push({ run: "control", checks: controlOut, measured: control });

  for (const d of DEFECTS) {
    await page.evaluate((css) => {
      let s = document.getElementById("__selftest_css__");
      if (!s) { s = document.createElement("style"); s.id = "__selftest_css__"; document.head.appendChild(s); }
      s.textContent = css;
    }, d.css);
    await page.waitForTimeout(350);
    const m = await page.evaluate(MEASURE);
    const out = {};
    for (const [name, fn] of Object.entries(CHECKS)) {
      const ok = !!fn(m);
      out[name] = ok;
      const shouldBe = name !== d.mustBreak;
      const mark = ok === shouldBe ? "✔" : "✘";
      console.log(`${mark} ${d.label.toUpperCase().padEnd(8)} ${name}  -> ${ok ? "PASS" : "FAIL"} (expected ${shouldBe ? "PASS" : "FAIL"})`);
      if (ok !== shouldBe) problems++;
    }
    results.runs.push({ run: d.label, mustBreak: d.mustBreak, checks: out, measured: m });
    await page.screenshot({ path: path.join(OUT, `selftest_${d.label}_1600.png`) });
    await page.evaluate(() => { const s = document.getElementById("__selftest_css__"); if (s) s.textContent = ""; });
    await page.waitForTimeout(250);
  }

  results.problems = problems;
  results.verdict = problems === 0
    ? "ALL CHECKS VALIDATED: every check is green on shipped markup and red under its own injected defect"
    : `UNVALIDATED: ${problems} check/defect pairing(s) did not behave as claimed`;
  fs.writeFileSync(path.join(OUT, "v70_02_selftest.json"), JSON.stringify(results, null, 1));
  console.log("\npageErrors:", errs.length ? errs : "none");
  console.log("VERDICT:", results.verdict);
  await browser.close();
  process.exit(problems === 0 ? 0 : 1);
})().catch(e => { console.error("FATAL", e); process.exit(2); });
