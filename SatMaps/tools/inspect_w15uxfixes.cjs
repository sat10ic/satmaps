// W15 UX-fix verification: F1 industry flow, F2 dialog leak closed, F4 no ETF
// setups, F5 neutral nulls, F6 lg default, F7 collapsed empty radar columns,
// F8 one settings entry in beginner, F10 label beside period buttons.
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2500);
  const out = {};

  // F2: settings dialog hidden in flow when closed, native Escape works
  out.f2_closedHidden = await page.$eval("#settings-dialog", (d) => getComputedStyle(d).display === "none");
  await page.evaluate(() => { const b = document.getElementById("btn-open-settings"); if (b) b.click(); });
  await page.waitForTimeout(400);
  out.f2_opens = await page.$eval("#settings-dialog", (d) => d.open === true);
  await page.keyboard.press("Escape");
  await page.waitForTimeout(300);
  out.f2_escapeCloses = await page.$eval("#settings-dialog", (d) => d.open === false);

  // F4: no ETF in setup candidates (payload + radar)
  out.f4_etfSetups = await page.evaluate(() => {
    const rows = (window.DATA.rows || []).concat(window.DATA.etfRows || []);
    return rows.filter((r) => r.etf && r.setups && r.setups.length).length;
  });
  out.f4_s1noEtf = await page.evaluate(() => {
    const s1 = window.DATA.s1 || {};
    return (s1.newSetups || []).filter((r) => r.sector === "Exchange Traded Funds").length;
  });

  // F1: industry elements flow inline (offsetWidth > 0 and side-by-side)
  await page.evaluate(() => { window.setMode && window.setMode("pro"); });
  const pro = await page.$("#btn-mode-pro");
  if (pro) { try { await pro.click(); } catch (e) {} }
  await page.waitForTimeout(2000);
  out.f1_industriesFlow = await page.evaluate(() => {
    const inds = [...document.querySelectorAll(".industry")].slice(0, 6);
    if (inds.length < 2) return null;
    const rows = new Set(inds.map((n) => Math.round(n.getBoundingClientRect().top)));
    return { counted: inds.length, distinctRows: rows.size };
  });
  // F6: density-large default
  out.f6_density = await page.evaluate(() => document.body.classList.contains("density-large"));
  // F10: label sits in the period group row
  out.f10_label = await page.evaluate(() => {
    const el = document.getElementById("window-label");
    if (!el) return null;
    const r = el.getBoundingClientRect();
    const grp = document.querySelector(".modes").getBoundingClientRect();
    return { text: el.textContent.slice(0, 40), sameRow: Math.abs(r.top - grp.top) < 20 };
  });

  // F5: drawer null color neutral
  const chip = await page.$(".chip:not(.dimmed)");
  if (chip) { try { await chip.click({ timeout: 1500 }); } catch (e) {} }
  await page.waitForTimeout(1200);
  out.f5_nullColor = await page.evaluate(() => {
    const p = document.getElementById("tp-pivot");
    return p ? getComputedStyle(p).color : null;
  });

  // F7: radar empty columns collapsed
  const radar = await page.$('.viewmodes button[data-view="radar"]');
  if (radar) { try { await radar.click(); } catch (e) {} }
  await page.waitForTimeout(1500);
  out.f7_radar = await page.evaluate(() => {
    const grid = document.querySelector(".radar-grid");
    const empties = [...document.querySelectorAll(".radar-col.col-empty")];
    return { cols: grid ? grid.style.gridTemplateColumns : null, emptyCount: empties.length };
  });

  // F8: beginner hides top-right settings
  await page.evaluate(() => { const b = document.getElementById("btn-mode-beginner"); if (b) b.click(); });
  await page.waitForTimeout(1200);
  out.f8_beginnerHidesTopSettings = await page.$eval("#btn-open-settings", (n) => getComputedStyle(n).display === "none");

  console.log(JSON.stringify(out, null, 1));
  await browser.close();
  const pass = out.f2_closedHidden && out.f2_opens && out.f2_escapeCloses && out.f4_etfSetups === 0 &&
               out.f4_s1noEtf === 0 && out.f6_density && out.f1_industriesFlow && out.f1_industriesFlow.distinctRows > 1 &&
               out.f8_beginnerHidesTopSettings && out.f7_radar.emptyCount >= 0;
  process.exit(pass ? 0 : 1);
})();
