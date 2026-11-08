#!/usr/bin/env node
"use strict";

// Cold built-artifact check for Flow's ink-flag sector headings.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const root = path.resolve(__dirname, "..");
const [artifactArg, wave] = process.argv.slice(2);
if (!artifactArg || !wave || !/^[a-z0-9_-]+$/i.test(wave)) {
  console.error("usage: node tools/sb_flow_flags_check.cjs <artifact.html> <unique-wave>");
  process.exit(2);
}
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(root, artifactArg);
if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
const out = path.join(root, "views", "audit", wave, "flow-flags");
if (fs.existsSync(out)) throw new Error("refusing to overwrite existing wave: " + out);
fs.mkdirSync(out, { recursive: true });
const report = {
  artifact: path.resolve(artifact),
  artifactSha256: crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase(),
  wave, captures: [], checks: [], failures: [], pageErrors: [], consoleErrors: [], remoteRequests: []
};
const check = (name, pass, evidence) => {
  report.checks.push({ name, pass: !!pass, evidence });
  if (!pass) report.failures.push(name);
};
const save = () => fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(report, null, 2));
const candidates = [path.join(root, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(root, "node_modules", "playwright"), "playwright"];
let chromium;
for (const candidate of candidates) { try { chromium = require(candidate).chromium; break; } catch (_) {} }
if (!chromium) throw new Error("Playwright unavailable");
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const url = "file:///" + artifact.replace(/\\/g, "/");
let browser;
(async () => {
  try {
    browser = await chromium.launch({ headless: true });
    for (const vp of [{ name: "desktop", width: 1600, height: 1000 }, { name: "laptop", width: 1280, height: 800 }]) {
      for (const edition of ["day", "night"]) {
        const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, colorScheme: edition === "night" ? "dark" : "light" });
        const page = await context.newPage();
        page.on("pageerror", e => report.pageErrors.push(String(e && e.message || e)));
        page.on("console", m => { if (m.type() === "error") report.consoleErrors.push(m.text()); });
        page.on("request", r => { if (!r.url().startsWith("file://")) report.remoteRequests.push(r.url()); });
        await page.addInitScript(() => {
          window.__flowFlagPaint = [];
          const proto = CanvasRenderingContext2D.prototype;
          for (const method of ["fillText", "fillRect"]) {
            const original = proto[method];
            proto[method] = function (...args) {
              try {
                if (this.canvas && this.canvas.matches(".bf-canvas")) {
                  const r = this.canvas.getBoundingClientRect();
                  window.__flowFlagPaint.push({ method, args: args.slice(0, 4), fill: this.fillStyle, font: this.font, rect: { x: r.x, y: r.y, w: r.width, h: r.height } });
                }
              } catch (_) {}
              return original.apply(this, args);
            };
          }
        });
        try {
          await page.goto(url, { waitUntil: "load", timeout: 180000 });
          await page.waitForFunction(() => typeof STATE !== "undefined", null, { timeout: 180000 });
          if (edition === "night") {
            await page.locator("#btn-open-settings").click();
            const toggle = page.locator("#dr-night-edition");
            if (!(await toggle.isChecked())) await toggle.check();
            await page.locator("#dr-save").click();
            await page.waitForFunction(() => document.documentElement.dataset.edition === "night", null, { timeout: 30000 });
          }
          await page.locator("#nav-more").click();
          await page.locator('#nav-more-menu [data-screen="flow"]').click();
          await page.waitForFunction(() => {
            const host = document.querySelector("#bubblewrap .bf-root");
            const canvas = host && host.querySelector("canvas.bf-canvas");
            if (!host || !canvas) return false;
            const r = canvas.getBoundingClientRect();
            return r.width > 0 && r.height > 0 && canvas.width > 0 && canvas.height > 0;
          }, null, { timeout: 30000 });
          await wait(1200);
          await page.evaluate(() => window.scrollTo(0, 0));
          const state = await page.evaluate(() => {
            const canvas = document.querySelector("#bubblewrap canvas.bf-canvas");
            const r = canvas.getBoundingClientRect();
            const flowRoot = canvas.closest(".bf-root");
            const buttons = [...document.querySelectorAll('#nav-more-menu [data-screen="flow"]')];
            return {
              theme: document.documentElement.dataset.theme,
              edition: document.documentElement.dataset.edition || "day",
              view: STATE.view,
              canvas: { width: canvas.width, height: canvas.height, rect: { x: r.x, y: r.y, width: r.width, height: r.height } },
              rootVisible: !!flowRoot && getComputedStyle(flowRoot).display !== "none" && r.width > 0 && r.height > 0,
              controls: buttons.length,
              paints: window.__flowFlagPaint || []
            };
          });
          const key = vp.name + "-" + edition;
          const shot = key + ".png";
          await page.screenshot({ path: path.join(out, shot), fullPage: false });
          const flags = state.paints.filter(p => p.method === "fillRect" && p.args[1] === 3 && p.args[3] === 18);
          const texts = state.paints.filter(p => p.method === "fillText" && Number(p.args[2]) === 12);
          check(key + " Flow route/canvas mounted", state.view === "bubbles" && state.rootVisible && state.canvas.width > 0 && state.canvas.height > 0, state);
          check(key + " one real More-menu Flow control is mounted", state.controls === 1, state.controls);
          check(key + " sector flags and labels painted", flags.length >= 1 && texts.length >= 1, { flags: flags.length, labels: texts.length });
          check(key + " header-label paint stays within canvas", flags.every(f => f.args[0] >= 0 && f.args[0] + f.args[2] <= state.canvas.rect.width + 1), flags.map(f => f.args.slice(0, 4)));
          report.captures.push({ key, viewport: vp, screenshot: shot, state: { ...state, paints: undefined }, flagCount: flags.length, labels: texts.length });
        } finally {
          await context.close();
          save();
        }
      }
    }
  } catch (e) {
    report.failures.push("probe exception: " + String(e && e.message || e));
    report.error = String(e && e.stack || e);
  } finally {
    if (browser) await browser.close();
    report.finishedAt = new Date().toISOString();
    save();
  }
  console.log(JSON.stringify({ artifactSha256: report.artifactSha256, captures: report.captures.length, checks: report.checks.length, failures: report.failures, pageErrors: report.pageErrors.length, consoleErrors: report.consoleErrors.length, remoteRequests: report.remoteRequests.length, report: path.join(out, "report.json") }, null, 2));
  process.exitCode = report.failures.length || report.pageErrors.length || report.consoleErrors.length || report.remoteRequests.length ? 1 : 0;
})();
