"use strict";

// Attribution-ID: attr-satmaps-luna-s46-cold-visible-inventory-20261003-001
// Read-only cold inventory for the isolated staging artifact. Routes use the
// product router; the only state change is entering 0 in the visible sizing field.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const ROOT = path.resolve(__dirname, "..");
const { chromium } = require(path.resolve(ROOT, "..", "unidesk_terminal", "node_modules", "playwright"));
const [artifactArg, outArg] = process.argv.slice(2);
if (!artifactArg || !outArg) throw new Error("Usage: node tools/s46_visible_text_inventory.cjs <staging.html> <new-output-directory>");
const artifact = path.resolve(ROOT, artifactArg);
const out = path.resolve(ROOT, outArg);
if (!fs.existsSync(artifact)) throw new Error("Artifact not found: " + artifact);
if (fs.existsSync(out)) throw new Error("Output directory already exists: " + out);
const sha = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
const screens = ["today", "market", "breadth", "setups", "record", "themes", "flow", "rrg", "matrix", "health", "lab"];
const report = { artifact, artifactSha256: sha, screens: {}, states: {}, errors: [], remoteRequests: [] };

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  page.on("pageerror", e => report.errors.push(String(e.message)));
  page.on("request", r => { if (!/^(file:|data:|blob:)/i.test(r.url())) report.remoteRequests.push(r.url()); });
  await page.goto("file:///" + artifact.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => [...document.querySelectorAll("#cards-map-slot .chip, .cards .chip")]
    .some(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }), { timeout: 45000 });
  for (const screen of screens) {
    const routed = await page.evaluate(s => {
      const e = window.SATMAPS_EXPLORE;
      if (!e) return false;
      if (s === "today") e.goToday(); else e.go(s);
      return s === "today" || !!e.SCREENS[s];
    }, screen);
    await page.waitForTimeout(900);
    report.screens[screen] = await page.evaluate(routed => ({
      routed,
      visibleHosts: [...document.querySelectorAll("#today,#map,#breadthwrap,#matrixwrap,#bubblewrap,#rrgwrap,#radarwrap,#trackwrap,#datahealthwrap,#labwrap")]
        .filter(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.display !== "none" && s.visibility !== "hidden"; })
        .map(e => e.id),
      visibleText: document.body.innerText,
    }), routed);
  }
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("lab"));
  await page.waitForTimeout(900);
  report.states.missingData = await page.evaluate(() => {
    const e = document.getElementById("lab-screen") || document.getElementById("labwrap");
    return { visible: !!(e && e.getBoundingClientRect().height), text: e ? e.innerText : document.body.innerText };
  });
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("setups"));
  await page.waitForTimeout(700);
  const summary = page.locator("#radar-sizing-details summary");
  if (await summary.count()) await summary.click();
  const risk = page.locator("#inp-risk-pct");
  await risk.fill("0");
  await risk.dispatchEvent("change");
  await page.waitForTimeout(250);
  const status = await page.locator("#sizing-input-status").innerText();
  const screenshot = path.join(out, "refusal-risk-zero.png");
  await page.screenshot({ path: screenshot, fullPage: false });
  report.states.refusalRiskZero = {
    inputValue: await risk.inputValue(),
    status,
    visibleText: await page.locator("body").innerText(),
    screenshot: path.relative(ROOT, screenshot).replace(/\\/g, "/"),
  };
  await browser.close();
  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2), "utf8");
  console.log(JSON.stringify({ out: path.relative(ROOT, out).replace(/\\/g, "/"), artifactSha256: sha,
    screens: Object.keys(report.screens), missingDataVisible: report.states.missingData.visible,
    refusalStatus: status, pageErrors: report.errors.length, remoteRequests: report.remoteRequests.length }, null, 2));
  if (!report.states.missingData.visible || !/risk|invalid|enter|within/i.test(status) || report.errors.length || report.remoteRequests.length) process.exitCode = 1;
})().catch(async e => { console.error(e); process.exit(1); });
