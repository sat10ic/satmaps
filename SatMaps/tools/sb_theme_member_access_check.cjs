"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const candidates = [
  path.join(__dirname, "..", "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(__dirname, "..", "node_modules", "playwright"), "playwright",
];
let chromium;
for (const candidate of candidates) { try { chromium = require(candidate).chromium; break; } catch (_) {} }
if (!chromium) throw new Error("Playwright unavailable");

const artifact = path.resolve(process.argv[2] || "");
const wave = process.argv[3];
if (!process.argv[2] || !wave || !/^[a-z0-9_-]+$/i.test(wave)) {
  console.error("usage: node tools/sb_theme_member_access_check.cjs <artifact.html> <unique-wave-id>");
  process.exit(2);
}
const out = path.join(__dirname, "..", "views", "audit", wave, "theme-member-access");
const reportPath = path.join(out, "report.json");
const report = { artifact: path.basename(artifact), artifactSha256: null, wave, checks: [], failures: [], pageErrors: [], remoteRequests: [], screenshots: [] };
let browser;
const check = (name, pass, evidence) => { report.checks.push({ name, pass: !!pass, evidence }); if (!pass) report.failures.push(name); };
const save = () => { fs.mkdirSync(out, { recursive: true }); fs.writeFileSync(reportPath, JSON.stringify(report, null, 2)); };
const fileUrl = "file:///" + artifact.replace(/\\/g, "/");

(async () => {
  try {
    if (!fs.existsSync(artifact)) throw new Error("artifact not found: " + artifact);
    report.artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
    browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const page = await context.newPage();
    page.on("pageerror", error => report.pageErrors.push(String(error && error.message || error)));
    page.on("console", message => { if (message.type() === "error") report.pageErrors.push("console: " + message.text()); });
    page.on("request", request => { if (!request.url().startsWith("file://")) report.remoteRequests.push(request.url()); });
    await page.goto(fileUrl, { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => typeof STATE !== "undefined" && document.querySelector("#map .card .cardhead .row1"), null, { timeout: 180000 });
    await page.locator("#fb-search").fill("Iron & Steel Products");
    await page.waitForFunction(() => [...document.querySelectorAll("#map .card")].some(card => {
      try { return decodeURIComponent(card.id.slice("card-".length)) === "Iron & Steel Products"; } catch (_) { return false; }
    }), null, { timeout: 15000 });
    const card = page.locator("#map .card").filter({ hasText: "Iron & Steel Products" }).first();
    const cardId = await card.getAttribute("id");
    const expectedThemeName = decodeURIComponent(String(cardId || "").slice("card-".length));
    await card.locator(".cardhead .row1").click();
    await page.waitForFunction(() => {
      const drawer = document.getElementById("theme-drawer");
      return !!(drawer && drawer.classList.contains("open") && !drawer.hidden && drawer.getBoundingClientRect().width > 0);
    }, null, { timeout: 15000 });
    await page.waitForTimeout(650);

    const membersBefore = await page.evaluate(expectedName => {
      const name = expectedName;
      const members = themeMembersFor(name).map(row => [row.s, valueOf(row, STATE.period)]);
      const title = document.getElementById("td-title")?.textContent.trim() || "";
      const options = [...document.querySelectorAll("#theme-drawer .td-member-picker-option")].map(el => ({ sym: el.dataset.sym, label: el.textContent.trim() }));
      const dots = [...document.querySelectorAll("#theme-drawer .td-dot")].map(el => [el.dataset.sym, Number(el.getAttribute("cx")), Number(el.getAttribute("cy"))]);
      return { name, title, period: STATE.period, members, options, dots };
    }, expectedThemeName);
    const option = sym => page.locator(`#theme-drawer .td-member-picker-option[data-sym="${sym}"]`);
    const optionA = membersBefore.options.find(item => item.sym === "AEROENTER");
    const optionT = membersBefore.options.find(item => item.sym === "TEMBO");
    check("target Theme contains both collision members with current measured return labels",
      membersBefore.name === "Iron & Steel Products" && membersBefore.title.includes("Iron & Steel Products") && !!optionA && !!optionT && /-0\.56%/.test(optionA.label) && /-0\.55%/.test(optionT.label),
      { dataThemeName: membersBefore.name, title: membersBefore.title, period: membersBefore.period, optionA, optionT, dotPositions: membersBefore.dots.filter(row => ["AEROENTER", "TEMBO"].includes(row[0])) });
    const picker = page.locator("#theme-drawer .td-member-picker");
    await picker.locator("summary").click();
    check("all measured members are represented by a real pointer/keyboard button list",
      await page.locator("#theme-drawer .td-member-picker-option").count() === membersBefore.members.length &&
        await option("AEROENTER").count() === 1 && await option("TEMBO").count() === 1,
      { optionCount: await page.locator("#theme-drawer .td-member-picker-option").count(), measuredMemberCount: membersBefore.members.length });
    const first = path.join(out, "iron-steel-member-list-desktop.png");
    await page.screenshot({ path: first }); report.screenshots.push(path.basename(first));

    async function waitForStock(sym) {
      await page.waitForFunction(expected => {
        const drawer = document.getElementById("drawer");
        return !!(STATE.selectedSymbol === expected && drawer && drawer.classList.contains("open") && !drawer.hidden);
      }, sym, { timeout: 15000 });
      const title = await page.locator("#d-symbol").textContent().catch(() => "");
      check(`selected ${sym} opens its actual stock drawer`, (await page.evaluate(() => STATE.selectedSymbol)) === sym && String(title).includes(sym), { selectedSymbol: await page.evaluate(() => STATE.selectedSymbol), title: String(title || "").trim() });
    }
    async function backToThemeAndEscape() {
      await page.locator("#d-theme-back").click();
      await page.waitForFunction(() => !!document.querySelector("#theme-drawer.open:not([hidden])"), null, { timeout: 15000 });
      await page.keyboard.press("Escape");
      await page.waitForFunction(() => !document.querySelector("#theme-drawer.open"), null, { timeout: 10000 });
      check("stock back control restores Theme and Escape closes it", true, { backVisible: true, escapeClosedTheme: true });
    }
    async function reopenTheme() {
      await card.locator(".cardhead .row1").click();
      await page.waitForFunction(() => !!document.querySelector("#theme-drawer.open:not([hidden])"), null, { timeout: 15000 });
      await page.waitForTimeout(350);
    }
    async function keyboardOpen(sym) {
      const summary = page.locator("#theme-drawer .td-member-picker summary");
      await summary.focus();
      await page.keyboard.press("Enter");
      for (let i = 0; i <= membersBefore.options.length; i++) {
        await page.keyboard.press("Tab");
        const focused = await page.evaluate(() => document.activeElement?.dataset?.sym || "");
        if (focused === sym) {
          await page.keyboard.press("Enter");
          return true;
        }
      }
      return false;
    }

    await option("AEROENTER").click();
    await waitForStock("AEROENTER");
    await backToThemeAndEscape();
    await reopenTheme();
    check("keyboard Tab reaches AEROENTER member action", await keyboardOpen("AEROENTER"), { method: "focus summary, Enter, Tab to named button, Enter" });
    await waitForStock("AEROENTER");
    await backToThemeAndEscape();
    await reopenTheme();
    await page.locator("#theme-drawer .td-member-picker summary").click();
    await option("TEMBO").click();
    await waitForStock("TEMBO");
    await backToThemeAndEscape();
    await reopenTheme();
    check("keyboard Tab reaches TEMBO member action", await keyboardOpen("TEMBO"), { method: "focus summary, Enter, Tab to named button, Enter" });
    await waitForStock("TEMBO");
    await backToThemeAndEscape();

    await card.locator(".cardhead .row1").click();
    await page.waitForFunction(() => !!document.querySelector("#theme-drawer.open:not([hidden])"), null, { timeout: 15000 });
    const after = await page.evaluate(expectedName => {
      const name = expectedName;
      return { name, period: STATE.period, members: themeMembersFor(name).map(row => [row.s, valueOf(row, STATE.period)]), dots: [...document.querySelectorAll("#theme-drawer .td-dot")].map(el => [el.dataset.sym, Number(el.getAttribute("cx")), Number(el.getAttribute("cy"))]) };
    }, expectedThemeName);
    check("member chooser does not change measured order, return values, or dot positions",
      JSON.stringify({ name: membersBefore.name, period: membersBefore.period, members: membersBefore.members, dots: membersBefore.dots }) === JSON.stringify(after),
      { before: { name: membersBefore.name, period: membersBefore.period, memberCount: membersBefore.members.length, targetDots: membersBefore.dots.filter(row => ["AEROENTER", "TEMBO"].includes(row[0])) }, after: { name: after.name, period: after.period, memberCount: after.members.length, targetDots: after.dots.filter(row => ["AEROENTER", "TEMBO"].includes(row[0])) } });

    report.memberSnapshot = { theme: membersBefore.name, period: membersBefore.period, memberCount: membersBefore.members.length, targets: [optionA, optionT], positions: membersBefore.dots.filter(row => ["AEROENTER", "TEMBO"].includes(row[0])) };
  } catch (error) {
    report.failures.push("uncaught: " + String(error && error.stack || error));
  } finally {
    report.pageErrors = [...new Set(report.pageErrors)];
    report.remoteRequests = [...new Set(report.remoteRequests)];
    report.ok = report.failures.length === 0 && report.pageErrors.length === 0 && report.remoteRequests.length === 0;
    report.finishedAt = new Date().toISOString();
    save();
    if (browser) await browser.close().catch(() => {});
    console.log(JSON.stringify({ ok: report.ok, sha256: report.artifactSha256, checks: report.checks.length, failures: report.failures, pageErrors: report.pageErrors.length, remoteRequests: report.remoteRequests.length, report: reportPath }, null, 2));
    if (!report.ok) process.exitCode = 1;
  }
})();
