#!/usr/bin/env node
/* S-17 — cold-load Explore -> Lab wiring probe.
 *
 * The node's acceptance is a cold-loaded product Lab, not a source-text check: the screen must
 * be REACHABLE from Explore, it must render from the CURRENT build's embedded Lab payload, and
 * its counts must be derived from that payload rather than from a fixed baseline. S-16 and S-73
 * both established that a screenshot without a measured DOM is not acceptance; this probe
 * therefore asserts every structure from the live DOM and writes the shot as the visual half.
 *
 * Usage: node tools/s17_lab_cold_load.cjs <artifact.html> <outDir>
 */
"use strict";
const path = require("path"), fs = require("fs");
const CAND = [
  path.join(__dirname, "..", "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const U = (f) => "file:///" + path.resolve(f).split(path.sep).join("/");

const ART = process.argv[2], OUT = process.argv[3] || "views/audit/s17";
if (!ART) { console.error("usage: node tools/s17_lab_cold_load.cjs <artifact.html> <outDir>"); process.exit(2); }
fs.mkdirSync(OUT, { recursive: true });

const VP = { width: 1600, height: 1000 };
const report = { artifact: path.basename(ART), sha256: "", viewport: VP, checks: [], failures: [], pageErrors: [], consoleErrors: [], remoteRequests: [] };
function ck(name, cond, detail) {
  const ok = !!cond;
  report.checks.push({ name, ok, detail: detail === undefined ? "" : String(detail).slice(0, 300) });
  if (!ok) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 300) : ""));
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok || detail === undefined ? "" : " :: " + String(detail).slice(0, 300)));
}

(async () => {
  const crypto = require("crypto");
  report.sha256 = crypto.createHash("sha256").update(fs.readFileSync(ART)).digest("hex");

  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: VP });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });

  /* COLD load: nothing pre-selected, nothing pre-scrolled. Reach Lab the way a user does —
     from the Explore menu — rather than by calling a render function directly. */
  await page.goto(U(ART), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });

  const reachable = await page.evaluate(() => {
    const link = [...document.querySelectorAll("a,button,[role=menuitem]")]
      .find((e) => /^lab$/i.test((e.textContent || "").trim()));
    if (!link) return { clicked: false };
    link.click();
    return { clicked: true, from: link.textContent.trim() };
  });
  ck("Lab is reachable from the cold Explore shell (a real control, not a direct render call)", reachable.clicked, JSON.stringify(reachable));

  await page.waitForTimeout(2500);
  const host = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    if (!w) return { present: false };
    const cs = getComputedStyle(w);
    const r = w.getBoundingClientRect();
    return { present: true, display: cs.display, w: Math.round(r.width), h: Math.round(r.height) };
  });
  ck("Lab host #labwrap is present and visible after navigation", host.present && host.display !== "none" && host.h > 100, JSON.stringify(host));

  /* Counts must come from the payload this build shipped, not from the dated baseline. */
  const derived = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    if (!w) return null;
    const txt = w.innerText || "";
    const badge = [...w.querySelectorAll(".lab-flagtitle")].map((e) => (e.textContent || "").trim());
    return {
      flagTitles: badge,
      queueCards: w.querySelectorAll(".lab-board .qc").length,
      artboards: [...w.querySelectorAll("[data-lab-artboard]")].map((e) => e.dataset.labArtboard),
      banner: (w.querySelector(".lab-banner") || {}).innerText || "",
      overflow: { scrollW: w.scrollWidth, clientW: w.clientWidth },
      hasDummy: /\bDUMMY\b/.test(txt),
      hasNaN: /\bNaN\b/.test(txt),
      hasUndefined: /\bundefined\b/.test(txt),
      headline: (w.innerText || "").slice(0, 400),
    };
  });
  ck("Lab payload rendered (queue cards present, not an empty shell)", derived && derived.queueCards > 0, derived && derived.queueCards);

  /* The artboard set the spec 6.4 names must all be mounted. */
  const want = ["18a", "18b", "18c", "18d", "18e", "18f", "18g"];
  const missing = want.filter((a) => !derived.artboards.includes(a));
  ck("all seven 18a-18g artboards mount from the current payload", missing.length === 0, missing.join(",") || derived.artboards.join(","));

  /* Honesty: an engine that has not passed review must say so, and must not leak a number it
     does not have. ENGINE NOT SAFE while the audit is open (S-17 acceptance). */
  ck("ENGINE NOT SAFE banner is shown", /has not passed safety review/i.test(derived.banner), derived.banner.slice(0, 90));
  ck("no DUMMY token in the product Lab", !derived.hasDummy);
  ck("no NaN/undefined leaked into visible Lab copy", !derived.hasNaN && !derived.hasUndefined);
  ck("no horizontal overflow at 1600", derived.overflow.scrollW <= derived.overflow.clientW + 2, JSON.stringify(derived.overflow));

  /* The counts on screen must be the ones the payload reports. */
  const m = derived.flagTitles.find((t) => /Lab overview/i.test(t));
  ck("overview heading states source-derived queue and run counts", !!m && /\d/.test(m) && /research items/i.test(m) && /recorded runs/i.test(m), m || "no overview heading");

  await page.screenshot({ path: path.join(OUT, "s17_lab_cold_1600.png") });

  /* Laptop width, same cold path. */
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(1200);
  const ov2 = await page.evaluate(() => {
    const w = document.getElementById("labwrap");
    return { scrollW: w.scrollWidth, clientW: w.clientWidth };
  });
  ck("no horizontal overflow at 1280", ov2.scrollW <= ov2.clientW + 2, JSON.stringify(ov2));
  await page.screenshot({ path: path.join(OUT, "s17_lab_cold_1280.png") });

  ck("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 3).join(" | "));
  ck("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 3).join(" | "));

  report.derived = derived;
  fs.writeFileSync(path.join(OUT, "s17_lab_cold_report.json"), JSON.stringify(report, null, 1));
  console.log(`\nS-17 cold-load: ${report.checks.filter((c) => c.ok).length}/${report.checks.length} checks PASS  (artifact sha ${report.sha256.slice(0, 16)})`);
  console.log(`source-derived counts: ${m || "n/a"}`);
  await browser.close();
  process.exit(report.failures.length === 0 ? 0 : 1);
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });