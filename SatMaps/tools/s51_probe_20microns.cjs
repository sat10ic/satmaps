"use strict";
// Focused probe: reproduce the 20MICRONS expand timeout on the staged artifact.
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const target = path.resolve(root, "views/staging/s51_entry_timeframes_20261004_hermes06.html");

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.setDefaultTimeout(8000);
  const log = [];
  page.on("pageerror", (e) => log.push("[pageerror] " + e.message));
  page.on("console", (m) => { if (m.type() === "error") log.push("[console] " + m.text()); });
  await page.goto(pathToFileURL(target).href);
  await page.locator("#header-search-button").click();
  await page.keyboard.press("Escape");

  for (const symbol of ["ABDL", "21STCENMGM", "20MICRONS"]) {
    await page.locator("#fb-search").fill(symbol);
    await page.locator("#fb-search").press("Enter");
    await page.locator("#drawer.open").waitFor();
    const state1 = await page.evaluate(() => ({
      aria: document.getElementById("d-setup-explain-toggle").getAttribute("aria-expanded"),
      hidden: document.getElementById("d-setup-explanation").hidden,
      symbol: document.getElementById("d-symbol").textContent,
    }));
    console.log(symbol, "after drawer open:", JSON.stringify(state1));
    // settle 400ms then re-read (is paint late?)
    await page.waitForTimeout(400);
    const state2 = await page.evaluate(() => ({
      aria: document.getElementById("d-setup-explain-toggle").getAttribute("aria-expanded"),
      hidden: document.getElementById("d-setup-explanation").hidden,
      observed: (document.getElementById("d-setup-explain-observed") || {}).textContent,
    }));
    console.log(symbol, "settled:", JSON.stringify(state2));
    const button = page.getByRole("button", { name: "Explain this setup", exact: true });
    await button.focus();
    const focused = await page.evaluate(() => document.activeElement && document.activeElement.id);
    console.log(symbol, "focused el:", focused);
    await page.keyboard.press("Enter");
    await page.waitForTimeout(600);
    const state3 = await page.evaluate(() => ({
      aria: document.getElementById("d-setup-explain-toggle").getAttribute("aria-expanded"),
      hidden: document.getElementById("d-setup-explanation").hidden,
    }));
    console.log(symbol, "after Enter:", JSON.stringify(state3));
    if (!state3.hidden) {
      // keyboard cycle like the review
      await page.keyboard.press("Space");
      await page.waitForTimeout(250);
      const s4 = await page.evaluate(() => document.getElementById("d-setup-explanation").hidden);
      console.log(symbol, "after Space (should be hidden):", s4);
      await button.click();
      await page.waitForTimeout(250);
      const s5 = await page.evaluate(() => document.getElementById("d-setup-explanation").hidden);
      console.log(symbol, "after re-click (should be visible):", s5);
    }
    await page.getByRole("button", { name: "Close drawer", exact: true }).click();
    await page.waitForTimeout(150);
  }
  console.log("errors:", JSON.stringify(log));
  await browser.close();
})().catch((e) => { console.error("PROBE FAILURE:", e.message); process.exitCode = 1; });
