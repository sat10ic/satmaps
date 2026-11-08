/* S-70 VISUAL PASS — the briefing surface, measured (host vision is timing out;
 * the repo convention is that the mechanical read is authoritative anyway).
 *
 * Injects the LABELED ready fixture, opens the sheet, and extracts the rendered
 * text in reading order with geometry, so the owner-facing copy of the Analyst
 * briefing can be READ — not just asserted. Reports:
 *   - every visible string with its font tier
 *   - any string that claims performance/efficacy (forbidden here)
 *   - any internal ID leaking into visible copy (DEC-xxx, rule ids, schema tokens)
 *   - overflow / clipping / font floor
 *   - the states' own wording, read in full
 *
 * CLI: <codex-node> tools/s70_visual_pass.cjs <artifact.html> [outdir] [fixtures.json]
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
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70");
fs.mkdirSync(OUT, { recursive: true });
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
const VP = { width: 1600, height: 1000 };

const FORBIDDEN = [
  [/\bguarantee(d)?\b/i, "a guarantee claim"],
  [/\bproven\b/i, "a 'proven' claim"],
  [/\b(win rate|hit rate|accuracy)\b/i, "a hit/win rate"],
  [/\b(buy|sell|short) (now|immediately)\b/i, "an order instruction"],
  [/\b(guaranteed|risk[- ]free)\b/i, "a risk-free claim"],
  [/\b(backtested|validated strategy)\b/i, "a validated-strategy claim"],
];
const ID_LEAK = [/\bDEC-\d{2,}\b/, /\bIPO_CAPACITY_RULE\b/, /\bentry_cols\b/, /\bs69-[a-z-]+\b/, /\bsatmaps\.[a-z_.]+\b/];

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });

  const extract = async () => page.evaluate(() => {
    const s = document.getElementById("analyst-sheet");
    if (!s) return null;
    const out = [];
    const walk = (n) => {
      for (const c of n.childNodes) {
        if (c.nodeType === 1) {
          const t = c.tagName;
          if (t === "SCRIPT" || t === "STYLE") continue;
          const cs = getComputedStyle(c);
          if (cs.display === "none" || cs.visibility === "hidden") continue;
          walk(c);
        } else if (c.nodeType === 3) {
          const txt = (c.textContent || "").replace(/\s+/g, " ").trim();
          if (txt.length < 2) continue;
          const p = c.parentElement;
          const cs = getComputedStyle(p);
          const r = p.getBoundingClientRect();
          out.push({ text: txt.slice(0, 240), fs: parseFloat(cs.fontSize), x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width) });
        }
      }
    };
    walk(s);
    out.sort((a, b) => (a.y - b.y) || (a.x - b.x));
    const sizes = {};
    out.forEach((o) => { const k = o.fs + "px"; sizes[k] = (sizes[k] || 0) + 1; });
    const clipped = [];
    s.querySelectorAll("*").forEach((e) => {
      if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === "hidden") {
        clipped.push({ cls: String(e.className).slice(0, 40), sw: e.scrollWidth, cw: e.clientWidth });
      }
    });
    return { lines: out, sizes, clipped: clipped.slice(0, 12), scrollW: s.scrollWidth, clientW: s.clientWidth };
  });

  const states = ["ready", "off", "cash", "withheld", "stale", "budget", "unavailable", "generating", "empty"];
  const result = { artifact: path.basename(artifact), viewport: VP, states: {} };
  let allBad = [], allId = [], allSmall = [];

  for (const st of states) {
    const d = FIX[st];
    await page.evaluate((doc) => {
      window.__SATMAPS_S69_PACK__ = doc.pack || null;
      window.__SATMAPS_S69_REPORT__ = doc.report || null;
      window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
      if (window.SatMapsAnalyst) { window.SatMapsAnalyst.closeSheet(); window.SatMapsAnalyst.boot(); }
    }, d);
    await page.evaluate((ov) => { if (ov) window.SatMapsAnalyst.openSheet({ override: ov }); else window.SatMapsAnalyst.openSheet(); }, d.override || null);
    await page.waitForTimeout(420);
    const ex = await extract();
    if (!ex) { result.states[st] = { error: "sheet did not open" }; continue; }
    const text = ex.lines.map((l) => l.text).join(" || ");
    const bad = FORBIDDEN.filter(([re]) => re.test(text)).map(([, n]) => n);
    const ids = ID_LEAK.filter((re) => re.test(text)).map((re) => String(re));
    const small = ex.lines.filter((l) => l.fs < 9.5).map((l) => l.fs + "px " + l.text.slice(0, 40));
    allBad = allBad.concat(bad.map((b) => st + ": " + b));
    allId = allId.concat(ids.map((i) => st + ": " + i));
    allSmall = allSmall.concat(small.map((s) => st + ": " + s));
    result.states[st] = {
      lineCount: ex.lines.length,
      forbiddenClaims: bad, idLeaks: ids,
      belowFloor: small, clipped: ex.clipped,
      sizes: ex.sizes, overflow: ex.scrollW - ex.clientW,
      /* the state's own wording, kept verbatim for the owner to read */
      copy: ex.lines.slice(0, 60),
    };
    if (st === "ready") await page.screenshot({ path: path.join(OUT, "s70_vp_ready_1600.png") });
    await page.evaluate(() => window.SatMapsAnalyst.closeSheet());
    await page.waitForTimeout(160);
  }

  result.summary = {
    forbiddenClaimsAnywhere: allBad, idLeaksAnywhere: allId, belowFloorAnywhere: allSmall,
  };
  fs.writeFileSync(path.join(OUT, "s70_visual_pass.json"), JSON.stringify(result, null, 1));

  console.log("state      lines  forbidden  idLeak  belowFloor  clipped  overflow");
  for (const st of states) {
    const s = result.states[st];
    if (!s || s.error) { console.log(st.padEnd(10), "ERROR", s && s.error); continue; }
    console.log(
      st.padEnd(10),
      String(s.lineCount).padStart(5),
      String(s.forbiddenClaims.length).padStart(9),
      String(s.idLeaks.length).padStart(7),
      String(s.belowFloor.length).padStart(10),
      String(s.clipped.length).padStart(8),
      String(s.overflow).padStart(9));
  }
  console.log("\nforbidden claims:", allBad.length ? allBad.join(" | ") : "none");
  console.log("internal-id leaks:", allId.length ? allId.join(" | ") : "none");
  console.log("below the 9.5px floor:", allSmall.length ? allSmall.slice(0, 6).join(" | ") : "none");
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });