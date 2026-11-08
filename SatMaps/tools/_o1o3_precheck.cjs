#!/usr/bin/env node
/* O1/O3 pre-check — §2.7 flip: wide-base names stay on the radar (O1) and
 * "Safe Execution Only" defaults off (O3).
 *
 * Runs the SAME measurements twice against the current artifact:
 *   --mode old  → the artifact's own (shipped) app.js            [control]
 *   --mode new  → the edited ui/js/app.js injected over the page  [candidate]
 * so the change is proven by an A/B pair, not by a single reading.
 *
 * __PAYLOAD_JSON__ (a build-time placeholder in app.js) is mapped to window.DATA.
 * Run foreground, plain:  node tools/_o1o3_precheck.cjs --mode new
 */
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);
const HERE = path.resolve(__dirname, "..");
const HTML_ARG = process.argv.includes("--html") ? process.argv[process.argv.indexOf("--html") + 1] : "market_map_2026-09-21.html";
const HTML_PATH = path.join(HERE, HTML_ARG);
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");
const MODE = (process.argv.includes("--mode") ? process.argv[process.argv.indexOf("--mode") + 1] : "new");

(async () => {
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e && e.message).slice(0, 200)));
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  await page.waitForTimeout(1200);

  if (MODE === "new") {
    const APP = fs.readFileSync(path.join(HERE, "ui", "js", "app.js"), "utf8")
      .replace(/__PAYLOAD_JSON__/g, "window.DATA");
    await page.addScriptTag({ content: "(function(){\n" + APP + "\n})();" });
    await page.waitForTimeout(1500);
  }

  const clickSafe = async (sel) => page.evaluate((s) => {
    // DOM click (like tools/test_w4.cjs): the view buttons live inside a bar whose
    // actionability Playwright may refuse (covered/animating), and a DOM click still
    // fires the app's own listener — which is what is being measured here.
    const el = document.querySelector(s);
    if (!el) return false;
    el.click();
    return true;
  }, sel);
  const RADAR_SEL = '.viewmodes button[data-view="radar"], button[data-view="radar"]';
  let clicked = await clickSafe(RADAR_SEL);
  await page.waitForTimeout(1500);
  // the artifact boots its own app asynchronously; if the first click landed before
  // the view listener was attached, click again once the app can answer for itself.
  let probe = await page.evaluate(() => document.querySelectorAll(".radar-card").length);
  if (probe === 0) { clicked = (await clickSafe(RADAR_SEL)) || clicked; await page.waitForTimeout(2500); }
  const diag = await page.evaluate(() => ({
    clicked_ok: true,
    modestatus: (document.getElementById("modestatus") || {}).textContent || null,
    radarwrap_display: document.getElementById("radarwrap") ? getComputedStyle(document.getElementById("radarwrap")).display : "no-node",
    radar_cards_any: document.querySelectorAll(".radar-card").length,
    radar_cards_data_sym: document.querySelectorAll(".radar-card[data-sym]").length,
    cards_ep_children: (document.getElementById("cards-ep") || { children: [] }).children.length,
    boot_flag: typeof window.DATA.booted === "undefined" ? "n/a" : String(window.DATA.booted),
  }));
  diag.first_click_ok = clicked;

  const res = await page.evaluate(() => {
    const rows = (window.DATA && window.DATA.rows) || [];
    const pool = rows.filter((r) => r.setups && r.setups.length > 0 && (r.ladder || 0) < 2);
    const poolWide = pool.filter((r) => r.wideBase);
    const cards = Array.from(document.querySelectorAll(".radar-card[data-sym]"));
    const cardSyms = cards.map((el) => el.dataset.sym);
    const visibleWide = cardSyms.filter((s) => {
      const r = rows.find((x) => x.s === s);
      return r && r.wideBase;
    });
    const badges = Array.from(document.querySelectorAll(".radar-card .badge-hazard"));
    const t2tBadges = badges.filter((b) => (b.className || "").indexOf("badge-t2t") >= 0);
    const cbSafe = document.getElementById("cb-safe-exec");
    const supp = document.getElementById("shortlist-suppression");
    const t2tRows = rows.filter((r) => Array.isArray(r.hazards) && r.hazards.indexOf("T2T") >= 0);
    return {
      pool_total: pool.length,
      pool_wide: poolWide.length,
      cards_visible: cards.length,
      cards_wide_visible: visibleWide.length,
      wide_syms_visible: visibleWide.slice(0, 12),
      col_badges: ["ep", "ipo", "pullback", "squeeze"].map((k) => {
        const el = document.getElementById("badge-" + k);
        return k + "=" + (el ? el.textContent : "?");
      }),
      st_counts: (document.getElementById("st-counts") || {}).textContent || null,
      suppression: supp ? supp.textContent : null,
      cb_safe_checked: cbSafe ? cbSafe.checked : null,
      hazard_badges_on_face: badges.length,
      t2t_badges_on_face: t2tBadges.length,
      t2t_badge_sample: t2tBadges[0] ? { text: t2tBadges[0].textContent.trim(), title: (t2tBadges[0].getAttribute("title") || "").slice(0, 120) } : null,
      t2t_rows_in_payload: t2tRows.length,
      t2t_rows_visible: cardSyms.filter((s) => t2tRows.some((r) => r.s === s)).length,
    };
  });
  res.mode = MODE;
  res.diag = diag;
  res.page_errors = errs.slice(0, 4);
  console.log(JSON.stringify(res, null, 1));

  const fails = [];
  if (MODE === "new") {
    if (!(res.cards_wide_visible > 0)) fails.push("O1: no wide-base name rendered on the radar");
    if (res.suppression && /wide-base/i.test(res.suppression)) fails.push("O1: suppression bar still claims wide-base removals");
    if (res.cb_safe_checked !== false) fails.push("O3: cb-safe-exec is not unchecked by default");
    if (res.t2t_rows_visible > 0 && res.t2t_badges_on_face === 0) fails.push("O3: a visible T2T row carries no hazard chip");
    if (res.page_errors.length) fails.push("page errors: " + JSON.stringify(res.page_errors));
  }
  console.log(fails.length ? "PRECHECK RED: " + fails.join(" · ") : "PRECHECK GREEN (" + MODE + ")");
  await browser.close();
  process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error("PRECHECK FATAL " + String(e && e.stack || e)); process.exit(2); });
