"use strict";
// S-51 cold review of the actual staged artifact: conserved payload spot checks,
// drawer "Explain this setup" interactions at 1600x1000 and 1280x800, the five
// source stages, eight entry alternatives, timeframe checklist (Data needed),
// invalidation copy, plan-line stability, screenshots. Isolated local browser.
// Usage: node tools/s51_cold_review.cjs <artifact.html> [baseline_payload.json]
// Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");
const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const baselinePath = process.argv[3]
  ? path.resolve(process.argv[3])
  : path.join(root, "views/audit/s50/candidate_payload.json");
const current = payload(target);
const baseline = JSON.parse(fs.readFileSync(baselinePath, "utf8"));
const report = { session: current.session, baseline: path.basename(baselinePath), checks: [], errors: [] };

// --- conserved payload sections (the diff tool does the full leaf diff; this is
// --- the direct same-artifact spot check)
assert.equal(current.session, baseline.session, "session");
// The artifact payload is evaluated to raw JS values; the baseline file went
// through a JSON roundtrip that rewrites -0 as 0 (and NaN as null) without any
// data meaning (verified identical -0 cells on the S-50 and S-51 artifacts).
// Normalize the live side through the same roundtrip before the deep compare;
// every real data difference still fails.
const normalized = (v) => JSON.parse(JSON.stringify(v));
for (const key of ["rows", "ipoRadar", "themePositionMap", "themeRanks", "journal", "callScore", "returnBenchmarks", "themes"]) {
  assert.deepEqual(normalized(current[key]), baseline[key], key + " conservation");
}
const rows = current.rows.data.map((a) => Object.fromEntries(current.rows.cols.map((c, i) => [c, a[i]])));
const REFUSAL = "never creates 75-minute or 15-minute candles from daily bars or sampled quotes";

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1600 ? 1000 : 800 } });
      page.setDefaultTimeout(20000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href);
      await page.locator("#header-search-button").click();
      await page.keyboard.press("Escape");

      for (const symbol of ["ABDL", "21STCENMGM", "20MICRONS"]) {
        const row = rows.find((r) => r.s === symbol);
        assert.ok(row, symbol + " row exists in the payload");
        await page.locator("#fb-search").fill(symbol);
        await page.locator("#fb-search").press("Enter");
        await page.locator("#drawer.open").waitFor();
        assert.equal(await page.locator("#d-symbol").textContent(), symbol);

        // app.js openDrawer() moves focus to the close button on a 50 ms timer
        // (W15-E7). Let that settle so a test-driven focus is not overwritten
        // between focus and key press (this raced once on 20MICRONS).
        await page.waitForFunction(() => {
          const a = document.activeElement;
          return !!a && a.id === "drawerclose";
        }, null, { timeout: 2000 }).catch(() => {});

        const planLines = ["#d-plan-entry-val", "#d-plan-stop-val", "#d-plan-size-val", "#d-plan-exit-val"];
        const planBefore = await page.evaluate((sels) => sels.map((s) => (document.querySelector(s) || {}).textContent), planLines);

        const button = page.getByRole("button", { name: "Explain this setup", exact: true });
        await page.waitForFunction(
          () => document.getElementById("d-setup-explain-toggle")?.getAttribute("aria-expanded") === "false",
          null, { timeout: 4000 }).catch(() => {});
        assert.equal(await button.getAttribute("aria-expanded"), "false");
        await button.press("Enter");
        const panel = page.locator("#d-setup-explanation");
        await panel.waitFor({ state: "visible" });
        assert.equal(await button.getAttribute("aria-expanded"), "true");

        // S-42 invariants must still hold
        assert.equal(await page.locator("#d-setup-explain-status").textContent(), "Not evaluated");
        const observed = await page.locator("#d-setup-explain-observed").textContent();
        assert.ok(observed.includes(current.session), "observed carries the session");
        for (const label of row.setups || []) assert.ok(observed.includes(label), "observed carries " + label);
        assert.equal(await panel.locator("canvas,svg").count(), 0, "no canvas/svg in the panel");

        // S-51 sections
        assert.equal(await panel.locator("#d-setup-explain-stages > li").count(), 5, "five stages");
        assert.equal(await panel.locator("#d-setup-explain-alternatives > li").count(), 8, "eight alternatives");
        assert.equal(await panel.locator("#d-setup-explain-timeframes .setup-explain-tf").count(), 3, "three timeframes");
        assert.equal(await panel.locator("#d-setup-explain-invalidation > li").count(), 5, "five invalidation bullets");
        assert.equal(await panel.locator("#d-setup-explain-conflicts > li").count(), 3, "three conflicts");

        const altStanding = await panel.evaluate((node) =>
          [...node.querySelectorAll("#d-setup-explain-alternatives .setup-explain-standing")].map((el) => el.textContent));
        assert.equal(altStanding.length, 8);
        for (const s of altStanding) assert.equal(s, "Source alternative - not selected here.");

        const tfStanding = await panel.evaluate((node) =>
          [...node.querySelectorAll("#d-setup-explain-timeframes .setup-explain-tf-standing")].map((el) => el.textContent));
        assert.deepEqual(tfStanding, ["Available - this screen's data is end-of-day.", "Data needed", "Data needed"]);

        const panelText = await panel.textContent();
        for (const [needle, label] of [
          [REFUSAL, "no-synthesis refusal"],
          ["left-side-high breakout", "left-side-high"],
          ["low or mid cheat", "cheats"],
          ["right-side tight area", "tight area"],
          ["inside bar or mini coil", "inside bar"],
          ["expansion-bar reversal", "expansion reversal"],
          ["PDH", "PDH"],
          ["ORB", "ORB"],
          ["SHANKARA", "SHANKARA case"],
          ["4.5%", "4.5% stop example"],
          ["mini coil or opening-range trigger", "mini coil refinement"],
          ["Gaps can skip a stop", "gap refusal copy"],
          ["slippage as an explicit reason", "slippage"],
          ["not the daily/weekly position map", "position-map separation"],
          ["6%-8%", "R-multiple example"],
          ["about 3R", "3R"],
          ["roughly 40%", "40% depth"],
          ["52%", "52% example"],
          ["Smartworks", "Smartworks"],
          ["scenario planning, not prediction certainty", "visualization discretion"],
          ["advanced and can increase stop-outs", "below-15min discipline"],
        ]) assert.ok(panelText.includes(needle), label + " present: " + needle);

        // plan lines must be untouched by the expansion
        const planAfter = await page.evaluate((sels) => sels.map((s) => (document.querySelector(s) || {}).textContent), planLines);
        assert.deepEqual(planAfter, planBefore, "plan lines stable across the explanation toggle");

        // overflow guard for the panel and every new host
        const overflow = await panel.evaluate((node) => {
          const hosts = ["#d-setup-explain-stages", "#d-setup-explain-alternatives", "#d-setup-explain-timeframes", "#d-setup-explain-invalidation", "#d-setup-explain-conflicts"];
          const bad = [];
          if (node.scrollWidth > node.clientWidth + 1) bad.push("panel");
          for (const h of hosts) {
            const el = node.querySelector(h);
            if (el && el.scrollWidth > el.clientWidth + 1) bad.push(h);
          }
          return bad;
        });
        assert.deepEqual(overflow, [], `no horizontal overflow at ${width}`);

        await button.scrollIntoViewIfNeeded();
        if (symbol === "ABDL") {
          await panel.screenshot({ path: path.join(root, "output/playwright", `s51-setup-${symbol}-${width}.png`) });
          await page.locator("#drawer").screenshot({ path: path.join(root, "output/playwright", `s51-detail-${symbol}-${width}.png`) });
        } else {
          await panel.screenshot({ path: path.join(root, "output/playwright", `s51-setup-${symbol}-${width}.png`) });
        }

        // keyboard toggle cycle (atomic locator presses: same focus+key, no interleave)
        await button.press("Space");
        assert.equal(await button.getAttribute("aria-expanded"), "false");
        await button.click();
        assert.equal(await button.getAttribute("aria-expanded"), "true");

        report.checks.push({ width, symbol, stages: 5, alternatives: 8, timeframes: tfStanding, refusal: true });
        await page.getByRole("button", { name: "Close drawer", exact: true }).click();
        assert.equal(await page.locator("#drawer.open").count(), 0);
      }
      await page.close();
    }
    assert.deepEqual(report.errors, []);
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.stack, report }, null, 2)); process.exitCode = 1; });
