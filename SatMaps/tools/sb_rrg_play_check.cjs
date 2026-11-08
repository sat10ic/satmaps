#!/usr/bin/env node
"use strict";

// Cold desktop/laptop verification for the RRG reveal. Requires an immutable
// artifact and a new output directory; never edits or overwrites prior evidence.
const assert = require("assert");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const root = path.resolve(__dirname, "..");
const artifact = path.resolve(process.argv[2] || "");
const output = path.resolve(process.argv[3] || "");
if (!process.argv[2] || !process.argv[3]) {
  console.error("Usage: node tools/sb_rrg_play_check.cjs <immutable-artifact.html> <new-output-directory>");
  process.exit(2);
}
if (!fs.existsSync(artifact) || !fs.statSync(artifact).isFile()) throw new Error(`artifact not found: ${artifact}`);
if (fs.existsSync(output)) throw new Error(`refusing to overwrite existing evidence directory: ${output}`);
fs.mkdirSync(output, { recursive: true });
const artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex");
const viewports = [{ name: "desktop-1600x1000", width: 1600, height: 1000 }, { name: "laptop-1280x800", width: 1280, height: 800 }];
const cases = viewports.flatMap((viewport) => ["day", "night"].map((edition) => ({ viewport, edition })));
const smokeOnly = process.argv[4] === "--smoke";
const selectedCases = smokeOnly ? cases.slice(0, 1) : cases;
const report = { artifact: path.basename(artifact), artifactSha256, output, requestedCases: selectedCases.length, cases: [], startedAt: new Date().toISOString(), limitations: ["The controller unit fixture covers offscreen cancellation; the built browser route keeps the tall RRG canvas intersecting the viewport at maximum document scroll, so this browser packet does not claim an offscreen event."] };

function digest(value) { return crypto.createHash("sha256").update(value).digest("hex"); }
function parseCssRgb(value) {
  const match = /^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)$/.exec(String(value));
  return match ? [Number(match[1]), Number(match[2]), Number(match[3]), match[4] === undefined ? 1 : Number(match[4])] : null;
}
function compositeCss(foreground, background) {
  const a = foreground[3] + background[3] * (1 - foreground[3]);
  if (!a) return [0, 0, 0, 0];
  return [0, 1, 2].map((i) => (foreground[i] * foreground[3] + background[i] * background[3] * (1 - foreground[3])) / a).concat(a);
}
function contrastRatio(a, b) {
  const luminance = (color) => {
    const [r, g, blue] = color.slice(0, 3).map((v) => {
      const channel = v / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * blue;
  };
  const first = luminance(a), second = luminance(b);
  return (Math.max(first, second) + 0.05) / (Math.min(first, second) + 0.05);
}
async function selectedButtonPaint(page, button) {
  const paint = await button.evaluate((element) => {
    const chain = [];
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      chain.push({ tag: node.tagName.toLowerCase(), id: node.id || null, className: typeof node.className === "string" ? node.className : null,
        color: style.color, backgroundColor: style.backgroundColor, backgroundImage: style.backgroundImage,
        opacity: style.opacity, fontSize: style.fontSize, rect: (() => { const r = node.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; })() });
    }
    return { chain, edition: document.documentElement.dataset.edition };
  });
  const foreground = parseCssRgb(paint.chain[0]?.color);
  let background = [255, 255, 255, 1];
  let unresolved = !foreground || paint.chain.some((node) => Number(node.opacity) !== 1 || node.backgroundImage !== "none");
  for (const node of [...paint.chain].reverse()) {
    const layer = parseCssRgb(node.backgroundColor);
    if (!layer) { unresolved = true; continue; }
    background = compositeCss(layer, background);
  }
  const result = { ...paint, foreground, effectiveBackground: background, contrast: foreground && !unresolved ? contrastRatio(foreground, background) : null,
    unresolvedReason: unresolved ? "non-rgb paint, background image, or ancestor opacity requires raster correlation" : null };
  return result;
}
async function screenshot(page, name) {
  const file = path.join(output, `${name}.png`);
  const bytes = await page.screenshot({ path: file, fullPage: false });
  return { file: path.basename(file), sha256: digest(bytes) };
}

async function setEditionThroughSettings(page, edition) {
  await page.locator("#btn-open-settings").click();
  const dialog = page.locator("#settings-dialog");
  await dialog.waitFor({ state: "visible" });
  const checkbox = page.locator("#dr-night-edition");
  if (edition === "night") {
    if (!(await checkbox.isChecked())) await checkbox.check();
    await page.locator("#dr-save").click();
    await page.waitForFunction(() => document.documentElement.dataset.edition === "night", null, { timeout: 30000 });
    await page.waitForTimeout(500);
  } else {
    assert.strictEqual(await checkbox.isChecked(), false, "fresh context starts in the Day edition");
    await page.locator("#dr-save").click();
    await page.locator("button.sm-close-btn").click();
    await page.waitForFunction(() => document.documentElement.dataset.edition !== "night");
  }
}

async function openRrg(page) {
  const more = page.locator("#nav-more");
  await more.click();
  const rrgItem = page.locator('#nav-more-menu [data-screen="rrg"]');
  await rrgItem.waitFor({ state: "visible", timeout: 10000 });
  await rrgItem.click();
  await page.waitForFunction(() => {
    const wrap = document.getElementById("rrgwrap");
    const canvas = document.getElementById("rrg");
    return wrap && getComputedStyle(wrap).display !== "none" && canvas && canvas.clientWidth > 0 && canvas.clientHeight > 0;
  }, null, { timeout: 30000 });
  await page.waitForTimeout(1800);
}

(async () => {
  let browser;
  try {
    browser = await chromium.launch({ headless: true });
    for (const { viewport, edition } of selectedCases) {
        const context = await browser.newContext({ viewport: { width: viewport.width, height: viewport.height } });
        const page = await context.newPage();
        const row = { viewport: viewport.name, edition, consoleErrors: [], pageErrors: [], remoteRequests: [], screenshots: [] };
        report.cases.push(row);
        page.on("console", (msg) => { if (msg.type() === "error") row.consoleErrors.push(msg.text().slice(0, 240)); });
        page.on("pageerror", (err) => row.pageErrors.push(String(err).slice(0, 240)));
        page.on("request", (request) => {
          const url = request.url();
          if (!/^(file:|data:|blob:|about:)/i.test(url)) row.remoteRequests.push(url.slice(0, 240));
        });
        try {
          row.stage = "cold file load";
          await page.goto(pathToFileURL(artifact).href, { waitUntil: "load", timeout: 60000 });
          row.stage = "Settings control availability";
          await page.waitForFunction(() => document.getElementById("btn-open-settings") && document.getElementById("nav-more") && document.querySelector('#nav-more-menu [data-screen="rrg"]'), null, { timeout: 30000 });
          row.stage = "real Settings edition change";
          await setEditionThroughSettings(page, edition);
          row.stage = "edition confirmation";
          const actualEdition = await page.locator("html").getAttribute("data-edition");
          assert.strictEqual(actualEdition === "night" ? "night" : "day", edition, "edition must be set through the visible Settings control");
          row.stage = "RRG route mount";
          await openRrg(page);

          row.stage = "static RRG baseline";
          const initial = await page.evaluate(() => {
            const canvas = document.getElementById("rrg");
            const rect = canvas.getBoundingClientRect();
            const note = document.getElementById("rrgnote")?.textContent || "";
            const match = note.match(/tails show last (\d+) available sessions/);
            return {
              note,
              tailCount: match ? Number(match[1]) : 0,
              ariaLabel: canvas.getAttribute("aria-label"),
              rect: { left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height },
              rowCount: document.querySelectorAll("#rrgtable tbody tr").length,
              playText: document.getElementById("btn-rrg-play")?.textContent,
              canvasData: canvas.toDataURL("image/png"),
            };
          });
          assert(initial.tailCount > 0, "RRG must have finite available history before Play is tested");
          assert(initial.rect.width > 0 && initial.rect.height > 0, "RRG canvas must have rendered geometry");
          assert(initial.ariaLabel.includes(`final ${initial.tailCount} available sessions`), "canvas accessible summary must name actual tail depth");
          assert(initial.rowCount > 0, "RRG table remains populated in its static default");
          assert.strictEqual(initial.playText, "Play RRG tail", "initial chart remains static until explicit Play");
          row.tailCount = initial.tailCount;
          row.rect = initial.rect;
          row.tableRows = initial.rowCount;
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-static`));

          row.stage = "small-multiples toggle and identity parity";
          const multiplesToggle = page.locator("#cb-rrg-multiples");
          const multiplesWrap = page.locator("#rrg-multiples");
          assert.strictEqual(await multiplesToggle.count(), 1, "RRG small-multiples control is present once");
          assert(await multiplesWrap.isHidden(), "small multiples remain collapsed in the static default");
          const expectedSectorNames = await page.locator("#rrgtable tbody button[data-rrg-sector]").allTextContents();
          await multiplesToggle.check();
          await page.waitForFunction(() => {
            const wrap = document.getElementById("rrg-multiples");
            return wrap && !wrap.hidden && wrap.querySelectorAll(".rrg-mini").length > 0;
          }, null, { timeout: 5000 });
          row.smallMultiplesSectorNames = await page.locator("#rrg-multiples .rrg-mini-cap").allTextContents();
          assert.deepStrictEqual(row.smallMultiplesSectorNames.map((label) => label.split(" · ")[0]), expectedSectorNames,
            "expanded small-multiples panels preserve the same validated sector identity/order as the main RRG table");
          row.smallMultiplesVisibleCount = await page.locator("#rrg-multiples .rrg-mini").count();
          assert.strictEqual(row.smallMultiplesVisibleCount, initial.rowCount,
            "the toggle mounts one real small-multiple panel per validated main-table sector");
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-small-multiples`));
          await multiplesToggle.uncheck();
          assert(await multiplesWrap.isHidden(), "unchecking the control restores the collapsed small-multiples state");

          row.stage = "sector selection pointer and keyboard";
          const sectorButtons = page.locator("#rrgtable tbody button[data-rrg-sector]");
          assert.strictEqual(await sectorButtons.count(), initial.rowCount, "each current sector row exposes one native selection button");
          const initialCanvas = await page.locator("#rrg").evaluate((canvas) => canvas.toDataURL("image/png"));
          const firstSector = sectorButtons.nth(0);
          row.initialSelectedSector = await firstSector.getAttribute("data-rrg-sector");
          await firstSector.click();
          await page.waitForFunction((name) => {
            const button = Array.from(document.querySelectorAll("#rrgtable tbody button[data-rrg-sector]"))
              .find((item) => item.getAttribute("data-rrg-sector") === name);
            return button && button.getAttribute("aria-pressed") === "true";
          }, row.initialSelectedSector, { timeout: 5000 });
          const selectedCanvas = await page.locator("#rrg").evaluate((canvas) => canvas.toDataURL("image/png"));
          assert.notStrictEqual(selectedCanvas, initialCanvas, "pointer selection repaints the RRG path without changing payload rows");
          row.selectedPointerButtonPaint = await selectedButtonPaint(page, firstSector);
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-selected-pointer-table`));
          await page.locator("#rrg").scrollIntoViewIfNeeded();
          await page.waitForTimeout(500);
          row.selectedPointerCanvasRect = await page.locator("#rrg").evaluate((canvas) => {
            const r = canvas.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height,
              viewportWidth: innerWidth, viewportHeight: innerHeight, visible: r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight };
          });
          assert(row.selectedPointerCanvasRect.visible, "selected chart screenshot must keep the plotted selection in the visible viewport");
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-selected-pointer-chart-visible`));
          const secondSector = sectorButtons.nth(1);
          row.keyboardSelectedSector = await secondSector.getAttribute("data-rrg-sector");
          await secondSector.focus();
          await secondSector.press("Enter");
          await page.waitForFunction((name) => {
            const button = Array.from(document.querySelectorAll("#rrgtable tbody button[data-rrg-sector]"))
              .find((item) => item.getAttribute("data-rrg-sector") === name);
            return button && button.getAttribute("aria-pressed") === "true" && document.activeElement === button;
          }, row.keyboardSelectedSector, { timeout: 5000 });
          assert.strictEqual(await sectorButtons.nth(0).getAttribute("aria-pressed"), "false", "keyboard selection clears the prior pressed state");
          row.selectedKeyboardButtonPaint = await selectedButtonPaint(page, secondSector);
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-selected-keyboard-table`));
          await page.locator("#rrg").scrollIntoViewIfNeeded();
          await page.waitForTimeout(500);
          row.selectedKeyboardCanvasRect = await page.locator("#rrg").evaluate((canvas) => {
            const r = canvas.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height,
              viewportWidth: innerWidth, viewportHeight: innerHeight, visible: r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight };
          });
          assert(row.selectedKeyboardCanvasRect.visible, "keyboard-selected chart screenshot must keep the plotted selection in the visible viewport");
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-selected-keyboard-chart-visible`));

          row.stage = "pointer playback and milestone frames";
          const button = page.locator("#btn-rrg-play");
          await button.click();
          assert.strictEqual(await button.isDisabled(), true, "Play locks while the one-shot reveal runs");
          const milestones = [...new Set([Math.min(3, initial.tailCount), Math.min(6, initial.tailCount)])]
            .filter((n) => n > 1 && n < initial.tailCount);
          for (const n of milestones) {
            await page.waitForFunction((count) => document.getElementById("rrg-play-status")?.textContent.includes(`${count} of`), n, { timeout: 5000 });
            const canvasData = await page.locator("#rrg").evaluate((canvas) => canvas.toDataURL("image/png"));
            assert.notStrictEqual(canvasData, initial.canvasData, `RRG canvas must repaint at the ${n}-session frame`);
            row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-play-${n}`));
            row.milestones = [...(row.milestones || []), n];
          }
          await page.waitForFunction(() => document.getElementById("rrg-play-status")?.textContent.startsWith("Complete · all "), null, { timeout: 5000 });
          assert.strictEqual(await button.isDisabled(), false, "Play control returns to enabled state after completion");
          assert.strictEqual(await page.locator("#rrgtable tbody tr").count(), initial.rowCount, "animation does not mutate current-value table rows");
          row.completedStatus = await page.locator("#rrg-play-status").textContent();
          row.screenshots.push(await screenshot(page, `${viewport.name}-${edition}-complete`));

          row.stage = "reduced motion path";
          await page.emulateMedia({ reducedMotion: "reduce" });
          await button.click();
          await page.waitForFunction(() => document.getElementById("rrg-play-status")?.textContent.startsWith("Reduced motion"), null, { timeout: 3000 });
          assert.strictEqual(await button.isDisabled(), false, "reduced-motion path does not lock the control");
          row.reducedMotionStatus = await page.locator("#rrg-play-status").textContent();

          row.stage = "route-away stop path";
          await page.emulateMedia({ reducedMotion: "no-preference" });
          await button.click();
          await page.locator("#nav-today").click();
          await page.waitForFunction(() => document.getElementById("rrg-play-status")?.textContent.startsWith("Full "), null, { timeout: 3000 });
          assert.strictEqual(await button.isDisabled(), false, "route-away cancellation restores the Play control");
          assert.strictEqual(await page.locator("#rrgwrap").evaluate((e) => getComputedStyle(e).display), "none", "RRG is hidden after navigating to Today");
          row.routeAwayStatus = await page.locator("#rrg-play-status").textContent();
          row.routeAwayView = await page.evaluate(() => window.STATE?.view || null);
          row.stage = "browser health";
          row.ok = row.consoleErrors.length === 0 && row.pageErrors.length === 0 && row.remoteRequests.length === 0;
        } catch (error) {
          row.error = String(error).slice(0, 1000);
          row.ok = false;
          try { row.failureScreenshot = await screenshot(page, `${viewport.name}-${edition}-failure`); } catch { /* page may not have loaded */ }
          row.failureSurface = await page.evaluate(() => ({
            title: document.title,
            settingsButton: !!document.getElementById("btn-open-settings"),
            rrgNav: !!document.querySelector('.viewmodes button[data-view="rrg"]'),
            dialogOpen: !!document.getElementById("settings-dialog")?.open,
            edition: document.documentElement.dataset.edition || null,
            routeDisplay: document.getElementById("rrgwrap") ? getComputedStyle(document.getElementById("rrgwrap")).display : null,
            status: document.getElementById("rrg-play-status")?.textContent || null,
            scrollTop: document.scrollingElement?.scrollTop ?? null,
            viewport: { width: innerWidth, height: innerHeight },
            canvasRect: (() => { const r=document.getElementById("rrg")?.getBoundingClientRect(); return r?{top:r.top,bottom:r.bottom,left:r.left,right:r.right,width:r.width,height:r.height}:null; })(),
          })).catch(() => null);
        } finally {
          await context.close();
        }
    }
  } catch (error) {
    report.fatal = String(error).slice(0, 1200);
  } finally {
    if (browser) await browser.close();
    report.finishedAt = new Date().toISOString();
    report.ok = !report.fatal && report.cases.length === selectedCases.length && report.cases.every((item) => item.ok);
    fs.writeFileSync(path.join(output, "report.json"), JSON.stringify(report, null, 2));
    console.log(JSON.stringify({ artifactSha256, output, cases: report.cases.map(({ viewport, edition, ok, error }) => ({ viewport, edition, ok, error })), fatal: report.fatal || null, report: path.join(output, "report.json") }, null, 2));
    if (!report.ok) process.exitCode = 1;
  }
})();
