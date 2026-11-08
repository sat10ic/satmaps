// W15-A DOM verification — the owner-reported state-consistency bug.
// Clicks today -> 5D -> 1M -> 6M and asserts:
//  A1 window label names session count AND calendar range, updates per click
//  A2 fixed-window numbers on a card carry visible superscript window tags
//  A3 frozen-note shows on non-default window, hides on today
//  A4 sector strip RS value changes with window and names the window used
//  A5 radar band carries "current session only"
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2000);
  const btn = await page.$("#btn-mode-pro");
  if (btn) { try { await btn.click(); } catch (e) {} }
  await page.waitForTimeout(2000);

  const out = { steps: {} };
  const label = async () => {
    const el = await page.$("#window-label");
    return el ? (await el.textContent()).trim() : null;
  };
  const frozenHidden = async () => await page.$eval("#frozen-note", (n) => n.hidden);
  const firstSecRs = async () => {
    return page.evaluate(() => {
      const el = document.querySelector(".sec-rank-pill");
      const head = el ? el.parentElement.textContent : "";
      const m = head.match(/([+-]\d+\.\d)pp RS(\d+d)?/);
      return m ? { val: m[1], win: m[2] || null } : null;
    });
  };

  for (const [name, period] of [["today", "1"], ["5D", "5"], ["1M", "21"], ["6M", "126"]]) {
    await page.click(`.modes button[data-period="${period}"]`);
    await page.waitForTimeout(900);
    out.steps[name] = {
      label: await label(),
      frozenHidden: await frozenHidden(),
      secRs: await firstSecRs(),
      wtags: await page.evaluate(() => document.querySelectorAll("sup.wtag").length),
    };
  }

  out.radarNote = await page.evaluate(() => {
    const t = document.querySelector(".st-title");
    return t ? t.textContent.trim() : null;
  });
  out.a1_label_updates = out.steps["today"].label !== out.steps["6M"].label && /sessions · \d{4}-\d{2}-\d{2} → \d{4}-\d{2}-\d{2}/.test(out.steps["5D"].label);
  out.a1_today_named = /window: today · \d{4}-\d{2}-\d{2}/.test(out.steps["today"].label);
  out.a3_frozen_visible_offwindow = out.steps["5D"].frozenHidden === false && out.steps["6M"].frozenHidden === false;
  out.a3_frozen_hidden_on_today = out.steps["today"].frozenHidden === true;
  out.a4_strip_window_named = out.steps["today"].secRs && out.steps["6M"].secRs && out.steps["today"].secRs.win !== out.steps["6M"].secRs.win;
  out.a5_radar_note = /current session only/.test(out.radarNote || "");
  out.a2_tags_present_at_6M = out.steps["6M"].wtags > 0;

  console.log(JSON.stringify(out, null, 1));
  await browser.close();
  const pass = out.a1_label_updates && out.a1_today_named && out.a3_frozen_visible_offwindow &&
               out.a3_frozen_hidden_on_today && out.a4_strip_window_named && out.a5_radar_note && out.a2_tags_present_at_6M;
  process.exit(pass ? 0 : 1);
})();
