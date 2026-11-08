"use strict";
// S-52 cold review of the actual staged artifact: independent recomputation of
// the management/exit panel over the embedded payload, plus real desktop
// interactions at 1600x1000 and 1280x800 with screenshots under views/audit/s52/.
// Expectations are derived from the ARTIFACT'S OWN payload, never hardcoded.
//
// Usage: node tools/s52_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const outDir = path.join(root, "views", "audit", "s52");
fs.mkdirSync(outDir, { recursive: true });
const data = payload(target);
const rows = data.rows;
const cols = rows.cols;
const idx = Object.fromEntries(cols.map((c, i) => [c, i]));
const rec = (row) => Object.fromEntries(cols.map((c, i) => [c, row[i]]));
const all = rows.data.map(rec);
const report = { session: data.session, artifact: path.basename(target), symbols: {}, checks: [], errors: [] };

// ---- pick fixtures from the payload itself ----------------------------------
// Four distinct cells are required so the UNKNOWN cases are really exercised:
//   liquid+event (observed measures), liquid+no-event, thin/circuit+event and
//   thin/circuit+no-event, plus one row whose own measures are MISSING
//   (null ADTV) so the "Not evaluated" path is proven on a real row and not
//   only on a synthetic fixture.
const ipo = all.filter((r) => r.ipo === true);
assert.ok(ipo.length > 0, "artifact carries IPO rows");
const isLiquid = (r) => (r.adtvCr === null || r.adtvCr === undefined ? false : r.adtvCr > 2)
  && Array.isArray(r.hazards) && !r.hazards.length;
const isThin = (r) => !isLiquid(r);
const hasEvent = (r) => !!r.epEvent;
const pick = (pred) => ipo.find(pred);
const liquidEvent = pick((r) => isLiquid(r) && hasEvent(r));
const liquidNoEvent = pick((r) => isLiquid(r) && !hasEvent(r));
const thinEvent = pick((r) => isThin(r) && hasEvent(r));
const thinNoEvent = pick((r) => isThin(r) && !hasEvent(r));
const nullMeasures = all.find((r) => r.adtvCr === null || r.adtvCr === undefined);
const nonIpo = all.find((r) => r.ipo !== true);
const fixtures = [
  ["liquid IPO with an admitted earnings join", liquidEvent, "observed measures + dated filing"],
  ["liquid IPO with NO earnings join", liquidNoEvent, "observed measures, event join absent"],
  ["thin IPO on a circuit, with an earnings join", thinEvent, "circuit band + hazards + volume caveat"],
  ["thin IPO on a circuit, NO earnings join", thinNoEvent, "circuit + hazards, no event join"],
  ["row whose own liquidity measure is missing", nullMeasures, "missing ADTV reads Not evaluated, not 0"],
  ["non-IPO row", nonIpo, "the panel is available but says nothing about management"],
].filter(([, row]) => row);
assert.ok(fixtures.length === 6, "six interaction fixtures drawn from the payload (found " + fixtures.length + ")");
assert.ok(liquidEvent && liquidNoEvent && thinEvent && thinNoEvent && nullMeasures,
  "all four cells plus a null-measure row exist in this payload");
assert.notEqual(liquidEvent.s, liquidNoEvent.s, "the two liquid fixtures are different names");
assert.notEqual(thinEvent.s, thinNoEvent.s, "the two thin fixtures are different names");
report.symbols = Object.fromEntries(fixtures.map(([label, row]) => [label, row.s]));
report.cells = {
  liquidEvent: liquidEvent.s, liquidNoEvent: liquidNoEvent.s,
  thinEvent: thinEvent.s, thinNoEvent: thinNoEvent.s,
  nullMeasures: nullMeasures.s, nonIpo: nonIpo.s,
};

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const height = width === 1600 ? 1000 : 800;
      const page = await browser.newPage({ viewport: { width, height } });
      page.setDefaultTimeout(30000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href, { timeout: 180000 });
      await page.waitForTimeout(1500);

      // the PLAN ticket values must be captured BEFORE opening the panel, so the
      // conservation claim is testable in-page: the panel must not move them.
      for (const [label, row] of fixtures) {
        await page.evaluate((sym) => { window.openDrawer(sym); }, row.s);
        await page.waitForTimeout(700);
        const before = await page.evaluate(() => ({
          entry: document.getElementById("d-plan-entry-val").textContent,
          stop: document.getElementById("d-plan-stop-val").textContent,
          size: document.getElementById("d-plan-size-val").textContent,
          exit: document.getElementById("d-plan-exit-val").textContent,
          drop: document.getElementById("d-drop-val").textContent,
        }));
        // open the product's own disclosure control (never a test-only hook)
        const clicked = await page.evaluate(() => {
          const d = document.getElementById("drawer");
          const btn = [...d.querySelectorAll("button")].find((b) => /explain this setup/i.test(b.textContent || ""));
          if (btn) { btn.click(); return true; }
          return false;
        });
        assert.ok(clicked, `[${width}] ${label}: the drawer exposes its own explain control`);
        await page.waitForTimeout(500);
        const after = await page.evaluate(() => ({
          entry: document.getElementById("d-plan-entry-val").textContent,
          stop: document.getElementById("d-plan-stop-val").textContent,
          size: document.getElementById("d-plan-size-val").textContent,
          exit: document.getElementById("d-plan-exit-val").textContent,
          drop: document.getElementById("d-drop-val").textContent,
        }));
        assert.deepEqual(after, before, `[${width}] ${label}: PLAN/ALERTS/DROP-IF unchanged by the panel`);

        const view = await page.evaluate(() => {
          const d = document.getElementById("drawer");
          const text = (sel) => (d.querySelector(sel) || {}).textContent || "";
          const riskCells = [...d.querySelectorAll(".setup-explain-risk-cell")].map((c) => ({
            label: c.querySelector(".setup-explain-risk-label").textContent,
            value: c.querySelector(".setup-explain-risk-value").textContent,
          }));
          return {
            status: text("#d-mgmt-status"),
            reason: text("#d-mgmt-status-reason"),
            questions: [...d.querySelectorAll("#d-setup-explain-mgmt > li")].map((li) => ({
              group: (li.querySelector(".setup-explain-group") || {}).textContent || "",
              answer: (li.querySelector(".setup-explain-answer") || {}).textContent || "",
              source: (li.querySelector(".setup-explain-src") || {}).textContent || "",
            })),
            refusal: text("#d-setup-explain-mgmt .setup-explain-refusal"),
            risk: Object.fromEntries(riskCells.map((c) => [c.label, c.value])),
            holdPivot: text("#d-setup-explain-holdpivot"),
            examples: [...d.querySelectorAll("#d-setup-explain-examples > li")].map((li) => li.textContent.trim()),
            stages: d.querySelectorAll("#d-setup-explain-stages > li").length,
            alternatives: d.querySelectorAll("#d-setup-explain-alternatives > li").length,
            timeframes: d.querySelectorAll("#d-setup-explain-timeframes .setup-explain-tf").length,
            conflicts: d.querySelectorAll("#d-setup-explain-conflicts > li").length,
          };
        });

        assert.equal(view.status, "Not evaluated", `[${width}] ${label}: management status`);
        assert.ok(view.reason.length > 40, `[${width}] ${label}: management reason rendered`);
        assert.equal(view.questions.length, 9, `[${width}] ${label}: nine management questions`);
        view.questions.forEach((q) => {
          assert.ok(/^Answer: Definition needed/.test(q.answer), `[${width}] ${label}: ${q.group} answer`);
          assert.ok(/Source: /.test(q.source), `[${width}] ${label}: ${q.group} attribution`);
        });
        assert.match(view.refusal, /reads no position, no order, no fill and no forward event calendar/);
        assert.match(view.holdPivot, /Eight-week HOLD \(source\)/);
        assert.match(view.holdPivot, /Eight-week PIVOT \(S-43\)/);
        assert.match(view.holdPivot, /Definition needed \/ Not tested/);
        assert.ok(view.examples.length >= 6, `[${width}] ${label}: source examples rendered`);
        // S-51 surfaces still render beside the new block
        assert.equal(view.stages, 5, `[${width}] ${label}: S-51 five stages intact`);
        assert.equal(view.alternatives, 8, `[${width}] ${label}: S-51 eight alternatives intact`);
        assert.equal(view.timeframes, 3, `[${width}] ${label}: S-51 three timeframes intact`);
        assert.equal(view.conflicts, 3, `[${width}] ${label}: S-51 three conflicts intact`);

        // the rendered risk grid must equal the payload's own measures
        const risk = view.risk;
        assert.ok(risk, `[${width}] ${label}: risk grid present`);
        assert.equal(risk["Next scheduled event"], "Not evaluated", `[${width}] ${label}: no forward calendar`);
        if (row.adtvCr === null || row.adtvCr === undefined) {
          assert.equal(risk["20-session ADTV"], "Not evaluated", `[${width}] ${label}: missing ADTV is Not evaluated`);
        } else {
          assert.equal(risk["20-session ADTV"], "₹" + Number(row.adtvCr).toFixed(2) + " Cr");
        }
        const expectedBand = row.circuitBand == null ? "Not evaluated" : String(row.circuitBand);
        assert.equal(risk["Circuit band"], expectedBand, `[${width}] ${label}: circuit band matches the payload`);
        const expectedHaz = Array.isArray(row.hazards)
          ? (row.hazards.length ? row.hazards.join(", ") : "none flagged in this row")
          : "Not evaluated";
        assert.equal(risk["Observed hazards"], expectedHaz, `[${width}] ${label}: hazards match the payload`);
        const expectedCaveat = row.volCaveat === true
          ? "circuit session - volume not comparable to a normal session"
          : (row.volCaveat === false ? "normal-session basis" : "Not evaluated");
        assert.equal(risk["Volume comparability"], expectedCaveat, `[${width}] ${label}: volume caveat matches`);
        const expectedT2t = row.isT2T === true ? "yes" : (row.isT2T === false ? "no" : "Not evaluated");
        assert.equal(risk["Square off (T2T)"], expectedT2t, `[${width}] ${label}: T2T matches the payload`);
        // no risk line may ever read a bare 0 as a substitute for a missing measure
        Object.entries(risk).forEach(([k, v]) => {
          if (k === "20-session ADTV") return;   // a real 0.00 Cr turnover is legitimate
          assert.ok(!/^(0|0\.0+)$/.test(String(v).trim()), `[${width}] ${label}: ${k} must not read 0`);
        });

        // no recommendation / certainty wording anywhere in the panel
        const panelText = await page.evaluate(() => {
          const p = document.getElementById("d-setup-explanation");
          return p ? p.textContent : "";
        });
        assert.ok(!/we recommend|recommended for you|best choice|guaranteed|risk[- ]free/i.test(panelText),
          `[${width}] ${label}: no recommendation or certainty wording`);
        assert.ok(!/\b(buy|sell now|place order)\b/i.test(panelText.replace(/selling into strength/gi, "")),
          `[${width}] ${label}: no imperative order wording`);

        if (width === 1600 && (row.s === fixtures[0][1].s || row.s === fixtures[4][1].s)) {
          const tag = row.s === fixtures[0][1].s ? "liquid" : "nullmeasures";
          const host = page.locator("#d-setup-explain-mgmt");
          await host.evaluate((n) => n.scrollIntoView({ block: "start" }));
          await page.waitForTimeout(300);
          await page.screenshot({ path: path.join(outDir, `s52-mgmt-${tag}-${width}-p0.png`) });
          await page.evaluate(() => {
            const el = document.getElementById("d-setup-explain-risk");
            const d = document.getElementById("drawer");
            let best = null, bestSh = 0;
            for (const cand of [d, ...d.querySelectorAll("*")]) {
              const sh = cand.scrollHeight || 0, ch = cand.clientHeight || 0;
              if (sh > ch + 40 && sh > bestSh) { best = cand; bestSh = sh; }
            }
            if (best) { best.setAttribute("data-s52-scroll", "1"); }
            if (el) el.scrollIntoView({ block: "start" });
          });
          await page.waitForTimeout(400);
          await page.screenshot({ path: path.join(outDir, `s52-mgmt-${tag}-${width}-p1.png`) });
        }
        report.checks.push({ width, label, symbol: row.s, questions: view.questions.length,
          riskLines: Object.keys(risk).length, planUnchanged: true });
      }

      // overflow discipline (newsprint acceptance: no horizontal scroll)
      const widths = await page.evaluate(() => {
        window.scrollTo(600, 0);
        const x = window.scrollX;
        window.scrollTo(0, 0);
        return { document: document.documentElement.scrollWidth, scrolledX: x };
      });
      assert.ok(widths.document <= width, `[${width}] page must not scroll horizontally: ${JSON.stringify(widths)}`);
      assert.equal(widths.scrolledX, 0, `[${width}] horizontal scroll attempt must not move the page`);
      const panelWidth = await page.evaluate(() => {
        const p = document.getElementById("d-setup-explanation");
        return { scrollW: p.scrollWidth, clientW: p.clientWidth };
      });
      assert.ok(panelWidth.scrollW <= panelWidth.clientW + 1,
        `[${width}] the explanation panel must not overflow internally: ${JSON.stringify(panelWidth)}`);
      await page.close();
    }
    assert.deepEqual(report.errors, [], "artifact reports no browser errors");
    fs.writeFileSync(path.join(outDir, "cold_review_report.json"), JSON.stringify(report, null, 1));
    console.log(JSON.stringify({ session: report.session, symbols: report.symbols,
      checks: report.checks.length, errors: report.errors.length }, null, 1));
    console.log("S-52 cold review: PASS (PLAN unchanged, nine Definition-needed questions, hold vs pivot separated, payload-derived risk grid, 1600/1280)");
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message, report }, null, 2)); process.exitCode = 1; });
