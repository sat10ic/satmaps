"use strict";
// S-53 IPO casebook DOM fixtures: mount lab.js on the REAL casebook dataset
// (design/data/ipo_casebook.json - a real-row fixture, not a synthetic one) and
// prove the section behaviour at a desktop width:
//   · coverage: 33 cases / 25 examples / 4 visual notes / 14 fields / 22 cautions
//   · family filters incl. the labelled EMPTY relisted category (no invented case)
//   · search, selection, detail provenance, group basis, hold-vs-pivot flag
//   · chart atlas: limits rendered, NO candles/SVG anywhere in the casebook
//   · review template: chain, fields, POST_TRADE_REVIEW Definition needed, cautions
//   · explicit source_unavailable state when the register is absent
//   · determinism and zero console/page errors on the fixture page
// Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(path.join(root, "ui", "js", "lab.js"), "utf8");
const styles = ["app.css", "lab.css"].map(name => fs.readFileSync(path.join(root, "ui", "css", name), "utf8")).join("\n");
const CASEBOOK = JSON.parse(fs.readFileSync(path.join(root, "design", "data", "ipo_casebook.json"), "utf8"));

let checks = 0;
const fails = [];
function check(label, fn) {
  checks += 1;
  try {
    fn();
    console.log("[PASS] " + label);
  } catch (err) {
    console.log("[FAIL] " + label + " :: " + err.message);
    fails.push(label);
  }
}

async function mountLab(browser, payload) {
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", error => errors.push(String(error)));
  page.on("console", message => { if (message.type() === "error") errors.push(`${message.type()}: ${message.text()}`); });
  await page.setContent("<main id=\"labwrap\"></main>");
  await page.addStyleTag({ content: styles });
  await page.evaluate((input) => { window.DATA = input; }, payload);
  await page.addScriptTag({ content: source });
  await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
  return { page, errors };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    // ---- scenario 1: the real casebook register ---------------------------------
    {
      const { page, errors } = await mountLab(browser, { lab: null, ipoCasebook: CASEBOOK });
      const section = page.locator("#lab-v1-artboard-ipo-casebook");
      await section.waitFor({ state: "visible" });
      const cards = section.locator(".lab-ipo-casebook-card");

      const status = await section.getAttribute("data-casebook-status");
      check("data-casebook-status is ok", () => assert.strictEqual(status, "ok"));
      for (const [attr, expected, label] of [
        ["data-casebook-cases", "33", "33 cases declared"],
        ["data-casebook-examples", "25", "25 examples declared"],
        ["data-casebook-visuals", "4", "4 visual notes declared"],
        ["data-casebook-sections", "3", "3 context sections declared"],
        ["data-casebook-conflicts", "1", "1 conflict entry declared"],
        ["data-casebook-fields", "14", "14 template fields declared"],
        ["data-casebook-cautions", "22", "22 cautions declared"],
        ["data-casebook-units", "103", "103 register units declared"],
        ["data-casebook-count-advance-reported", "23", "23 winner cases"],
        ["data-casebook-count-failed-base", "7", "7 failed-base cases"],
        ["data-casebook-count-reset", "2", "2 reset cases"],
        ["data-casebook-count-demerged", "1", "1 demerged case"],
        ["data-casebook-count-relisted", "0", "0 relisted cases (cross-reference only)"],
        ["data-selected-cohort-count", "33", "all 33 cases selected by default"],
      ]) {
        const value = await section.getAttribute(attr);
        check(label, () => assert.strictEqual(value, expected));
      }

      const cardCount = await cards.count();
      check("all 33 case cards listed", () => assert.strictEqual(cardCount, 33));
      const sectionText = await section.evaluate((node) => node.textContent);
      check("all 103 unit ids render somewhere in the casebook section", () => {
        const missing = CASEBOOK.unitIndex.map((u) => u.uid).filter((uid) => !sectionText.includes(uid));
        assert.deepStrictEqual(missing, [], "missing uids: " + missing.slice(0, 5).join(", "));
      });

      // ---- family filters -------------------------------------------------------
      const category = page.locator("#lab-ipo-casebook-category");
      await category.selectOption("failed_base");
      let shown = Number(await section.getAttribute("data-selected-cohort-count"));
      let listed = await cards.count();
      const failedText = await section.locator(".lab-ipo-casebook-list").textContent();
      check("failed_base filter shows the 7 source-called failures", () => {
        assert.strictEqual(shown, 7);
        assert.strictEqual(listed, 7);
        for (const uid of ["S1-CASE-11", "S1-CASE-12", "S1-CASE-13", "S1-CASE-16", "S1-CASE-24", "S1-CASE-25", "S2-CASE-01"]) {
          assert.ok(failedText.includes(uid), "missing " + uid);
        }
      });
      await category.selectOption("advance_reported");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("winner filter shows 23", () => assert.strictEqual(shown, 23));
      await category.selectOption("reset");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("reset filter shows 2", () => assert.strictEqual(shown, 2));
      await category.selectOption("demerged");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("demerged filter shows 1", () => assert.strictEqual(shown, 1));
      await category.selectOption("relisted");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      const notEvaluated = await section.getAttribute("data-casebook-not-evaluated");
      const noticeText = await section.locator(".lab-ipo-casebook-not-evaluated").textContent();
      check("relisted filter shows 0 and states the S3-CON-11 / S-42 cross-reference", () => {
        assert.strictEqual(shown, 0);
        assert.strictEqual(notEvaluated, "true");
        assert.ok(noticeText.includes("S3-CON-11") && noticeText.includes("S-42"), "notice: " + noticeText.slice(0, 120));
      });
      await category.selectOption("all");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("reset to all restores 33", () => assert.strictEqual(shown, 33));

      // ---- search ---------------------------------------------------------------
      const query = page.locator("#lab-ipo-casebook-query");
      await query.fill("DMART");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      listed = await cards.count();
      check("search DMART finds exactly 1 case", () => {
        assert.strictEqual(shown, 1);
        assert.strictEqual(listed, 1);
      });
      await query.fill("HARIOMPIPE");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("search HARIOMPIPE finds 1 case", () => assert.strictEqual(shown, 1));
      await query.fill("");
      shown = Number(await section.getAttribute("data-selected-cohort-count"));
      check("clearing the search restores 33", () => assert.strictEqual(shown, 33));

      // ---- detail: DMART carries winner + failed base + reset --------------------
      await section.locator(".lab-ipo-casebook-card[data-uid='S2-CASE-01']").click();
      const detail = section.locator(".lab-ipo-casebook-detail");
      const detailText = await detail.textContent();
      check("DMART detail: three families with verbatim bases", () => {
        assert.ok(detailText.includes("S2-CASE-01"));
        assert.ok(detailText.includes("it failed quickly and was stopped"), "failed-base basis");
        assert.ok(detailText.includes("a base reset rather than adverse weakness"), "reset basis");
        assert.ok(detailText.includes("reports total return around 109.52%"), "advance basis");
      });
      check("DMART detail: SOURCE_REPORTED + provenance + hold-vs-pivot", () => {
        assert.ok(detailText.includes("SOURCE_REPORTED"));
        assert.ok(detailText.includes("S2 · pages 4, 5, 6, 7, 8"), "provenance line");
        assert.ok(detailText.includes("eight-week hold (source)"), "hold flag verbatim");
        assert.ok(detailText.includes("Definition needed / Not tested"), "S-43 pivot standing");
      });
      check("DMART detail: no imperative or certainty wording in the casebook prose", () => {
        const prose = detailText.replace(/selling into strength/gi, "");
        assert.ok(!/we recommend|guaranteed|risk[- ]free|place order|buy now|sell now/i.test(prose), "found imperative wording");
      });

      // ---- chart atlas: limits rendered, NO candles anywhere --------------------
      const atlasText = await section.locator(".lab-ipo-casebook-atlas").textContent();
      check("chart atlas: the four limits incl. the TraderLion blank limitation", () => {
        assert.strictEqual(CASEBOOK.chartAtlas.limits.length, 4);
        assert.ok(atlasText.includes("web-embed placeholders that render blank"), "blank-chart limit");
        assert.ok(atlasText.includes("NOT reconstructed"), "not-reconstructed standing");
        assert.ok(atlasText.includes("no candles are drawn"), "no-candles standing");
      });
      const visualCount = await section.locator(".lab-ipo-casebook-visual").count();
      check("chart atlas: all 4 visual notes render with their chart limits", () => assert.strictEqual(visualCount, 4));
      const svgCount = await section.locator("svg").count();
      const candleCount = await section.locator("[class*='candle']").count();
      const imgCount = await section.locator("img").count();
      check("NO candles / SVG / chart images anywhere in the casebook section", () => {
        assert.strictEqual(svgCount, 0, "zero svg elements");
        assert.strictEqual(candleCount, 0, "zero candle-classed elements");
        assert.strictEqual(imgCount, 0, "zero img elements");
      });

      // ---- review template ------------------------------------------------------
      const templateText = await section.locator(".lab-ipo-casebook-template").textContent();
      const fieldCount = await section.locator(".lab-ipo-casebook-field").count();
      const chainCount = await section.locator(".lab-ipo-casebook-chain-step").count();
      check("template: 14 fields and the manual's 10-step chain", () => {
        assert.strictEqual(fieldCount, 14);
        assert.strictEqual(chainCount, 10);
      });
      check("template: POST_TRADE_REVIEW is Definition needed and owns S-53", () => {
        assert.ok(templateText.includes("POST_TRADE_REVIEW"));
        assert.ok(templateText.includes("Definition needed"));
        assert.ok(templateText.includes("owner: S-53 (this casebook)"));
        assert.ok(templateText.includes("owner: S-49"), "sibling step owner named");
      });
      const cautionCount = await section.locator(".lab-ipo-casebook-caution").count();
      const cautionGroupCount = await section.locator(".lab-ipo-casebook-caution-group").count();
      check("template: 22 cautions across the four groups", () => {
        assert.strictEqual(cautionCount, 22);
        assert.strictEqual(cautionGroupCount, 4);
      });
      const hindsightText = await section.locator(".lab-ipo-casebook-caution-group").first().textContent();
      check("hindsight cautions render verbatim", () => {
        assert.ok(hindsightText.includes("A later winner does not prove the real-time entry was valid."));
      });
      check("template: failures / exceptions / unknowns / hindsight pointers", () => {
        assert.ok(templateText.includes("NOL-OUT-12") && templateText.includes("NOL-OUT-13"));
        assert.ok(templateText.includes("NOL-OUT-14") && templateText.includes("NOL-AH-01"));
      });

      // ---- examples -------------------------------------------------------------
      const exampleCount = await section.locator(".lab-ipo-casebook-example").count();
      const difficultyCount = await section.locator(".lab-ipo-casebook-difficulty").count();
      check("examples: 25 rows, 7 difficulty chips", () => {
        assert.strictEqual(exampleCount, 25);
        assert.strictEqual(difficultyCount, 7);
      });
      const exampleText = await section.locator(".lab-ipo-casebook-examples").textContent();
      check("examples: the skipped/difficult lessons render verbatim", () => {
        assert.ok(exampleText.includes("skipped because of entry location"));
        assert.ok(exampleText.includes("Repeated failed/tight entries"));
        assert.ok(exampleText.includes("phonetically"), "phonetic limit stated");
      });

      // ---- determinism + errors -------------------------------------------------
      // two fresh mounts in the DEFAULT state must render identical content
      await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
      const first = await page.locator("#lab-v1-artboard-ipo-casebook").evaluate((node) => node.getAttribute("data-selected-cohort-count") + "|" + node.textContent.length);
      await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
      const second = await page.locator("#lab-v1-artboard-ipo-casebook").evaluate((node) => node.getAttribute("data-selected-cohort-count") + "|" + node.textContent.length);
      check("two fresh mounts render deterministically", () => assert.strictEqual(first, second));
      check("fixture page reports no console/page errors", () => assert.deepStrictEqual(errors, []));
      await page.close();
    }

    // ---- scenario 2: register absent -> explicit unavailable state --------------
    {
      const { page, errors } = await mountLab(browser, { lab: null });
      const section = page.locator("#lab-v1-artboard-ipo-casebook");
      await section.waitFor({ state: "visible" });
      const status = await section.getAttribute("data-casebook-status");
      const text = await section.textContent();
      const cardCount = await section.locator(".lab-ipo-casebook-card").count();
      check("absent register: source_unavailable state, nothing invented", () => {
        assert.strictEqual(status, "source_unavailable");
        assert.ok(text.includes("casebook register is not present"), "explicit reason");
        assert.strictEqual(cardCount, 0, "no fabricated case");
      });
      check("absent register: no console/page errors", () => assert.deepStrictEqual(errors, []));
      await page.close();
    }
  } finally {
    await browser.close();
  }
  if (fails.length) {
    console.log(`RECEIPT: ${checks - fails.length} passed, ${fails.length} failed`);
    process.exitCode = 1;
  } else {
    console.log(`RECEIPT: ${checks} passed, 0 failed`);
    console.log("S-53 casebook DOM fixtures: ALL PASS");
  }
})().catch((error) => { console.error(JSON.stringify({ failure: error.message }, null, 1)); process.exitCode = 1; });
