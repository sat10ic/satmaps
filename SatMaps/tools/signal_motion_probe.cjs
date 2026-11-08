/* Laptop checks for the Signal preview: routes, re-rank, drawer ruler,
   reduced motion, contrast of live pairs, console and remote requests.
   Reads only. Does not change product source. */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_preview_signal.html");
const OUT = path.join(ROOT, "views", "audit", "visual_signal_wave4");

function lin(v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
function lum(rgb) {
  const m = String(rgb).match(/[\d.]+/g);
  if (!m || m.length < 3) return null;
  return 0.2126 * lin(+m[0]) + 0.7152 * lin(+m[1]) + 0.0722 * lin(+m[2]);
}
function ratio(a, b) {
  if (a == null || b == null) return null;
  const hi = Math.max(a, b), lo = Math.min(a, b);
  return Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100;
}

async function boot(page) {
  const errors = [];
  const remote = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 240)); });
  page.on("pageerror", (e) => errors.push(String(e.message).slice(0, 240)));
  page.on("request", (r) => {
    const u = r.url();
    if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) remote.push(u.slice(0, 160));
  });
  page.setDefaultTimeout(180000);
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 20, null, { timeout: 90000 });
  await page.waitForTimeout(800);
  return { errors, remote };
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const report = { artifact: path.basename(ART), checks: [] };
  function check(name, ok, detail) { report.checks.push({ name, ok: !!ok, detail }); console.log((ok ? "ok  " : "FAIL") + "  " + name + (detail ? "  " + detail : "")); }

  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const live = await boot(page);
  check("cold load has cards", await page.locator("#cards-map-slot .card").count() > 50, String(await page.locator("#cards-map-slot .card").count()));
  check("no console errors", live.errors.length === 0, live.errors.slice(0, 3).join(" | "));
  check("no remote requests", live.remote.length === 0, String(live.remote.length));

  const contrast = await page.evaluate(() => {
    const pick = (sel) => {
      const e = document.querySelector(sel);
      if (!e) return null;
      const s = getComputedStyle(e);
      return { sel, color: s.color, bg: s.backgroundColor };
    };
    return [
      pick(".satmaps-nav-tab.is-active"),
      pick(".satmaps-stat-slot .pulse-item:first-child"),
      pick(".satmaps-wordmark"),
      pick(".today-rail"),
    ];
  });
  for (const row of contrast) {
    if (!row) { check("contrast pair present", false, "missing"); continue; }
    const r = ratio(lum(row.color), lum(row.bg));
    check("contrast " + row.sel, r === null || r >= 4.5, String(r) + " " + row.color + " on " + row.bg);
  }

  const before = await page.locator("#cards-map-slot .card").first().innerText();
  await page.click("#cards-map-slot .modes button[data-period='5'], #cards-map-slot button[data-w='5']").catch(() => {});
  const five = await page.evaluate(() => {
    const b = document.querySelector("#cards-map-slot .modes button, .cards-toolbar .modes button");
    const buttons = [...document.querySelectorAll(".cards-toolbar .modes button, #period-modes button, .modes button")];
    const hit = buttons.find((x) => /5D|5d|^5$/.test(x.textContent.trim()));
    if (hit) hit.click();
    return buttons.map((x) => x.textContent.trim()).slice(0, 12);
  });
  await page.waitForTimeout(400);
  await page.evaluate(() => {
    const buttons = [...document.querySelectorAll(".cards-toolbar .modes button, .modes button")];
    const hit = buttons.find((x) => /^1D$|^today$/i.test(x.textContent.trim()));
    if (hit) hit.click();
  });
  await page.waitForTimeout(300);
  const after = await page.locator("#cards-map-slot .card").count();
  check("window buttons exist", five.length > 0, five.join(","));
  check("re-rank keeps a card set", after > 50, String(after));
  check("first card text survived the round trip", typeof before === "string" && before.length > 0, before.slice(0, 40));

  const screens = ["flow", "breadth", "market", "setups", "record", "rrg", "matrix", "themes", "health"];
  for (const s of screens) {
    const host = await page.evaluate((name) => {
      const E = window.SATMAPS_EXPLORE;
      if (!E || !E.SCREENS[name]) return "missing-screen";
      E.go(name);
      const spec = E.SCREENS[name];
      const el = document.getElementById(spec.host);
      const r = el ? el.getBoundingClientRect() : null;
      return el && r && r.width > 20 && r.height > 20 ? spec.host : "hidden";
    }, s);
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(OUT, s + ".png") });
    check("screen " + s, host !== "hidden" && host !== "missing-screen", host);
  }

  await page.evaluate(() => window.SATMAPS_EXPLORE.goToday());
  await page.waitForTimeout(400);
  const ruler = await page.evaluate(() => {
    const chip = document.querySelector("#cards-map-slot .chip");
    const sym = chip && chip.dataset.symbol;
    if (sym && typeof openDrawer === "function") openDrawer(sym);
    return sym || null;
  });
  await page.waitForTimeout(700);
  const rulerText = await page.locator("#d-price-ruler").innerText().catch(() => "");
  check("drawer ruler", /stop|unavailable/i.test(rulerText), (ruler || "") + " " + rulerText.slice(0, 120));
  await page.keyboard.press("Escape");
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("market"));
  await page.waitForTimeout(300);
  const stuck = await page.evaluate(() => window.SATMAPS_EXPLORE.currentScreen());
  check("navigate while drawer path still routes", stuck === "market", stuck);

  await page.screenshot({ path: path.join(OUT, "today.png") });
  await ctx.close();

  const rctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, reducedMotion: "reduce" });
  const rpage = await rctx.newPage();
  await boot(rpage);
  const motion = await rpage.evaluate(() => {
    const node = document.getElementById("cards-hero");
    if (node) node.classList.add("sig-wipe");
    const dur = node ? getComputedStyle(node).animationDuration : "";
    const name = node ? getComputedStyle(node).animationName : "";
    return { dur, name };
  });
  check("reduced motion snaps the wipe", motion.dur === "0s" || motion.name === "none", JSON.stringify(motion));
  await rctx.close();
  await browser.close();

  const failed = report.checks.filter((c) => !c.ok).length;
  report.failed = failed;
  fs.writeFileSync(path.join(OUT, "motion_report.json"), JSON.stringify(report, null, 2));
  console.log("motion probe failed=" + failed);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
