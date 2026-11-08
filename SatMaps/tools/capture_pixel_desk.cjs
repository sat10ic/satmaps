"use strict";
const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));
const out = path.join(SATMAPS, "design", "views");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + SATMAPS.replace(/\\/g, "/") + "/design/prototype/rts_game.html", { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 12000 });
  const ack = await page.$("#brief-ack");
  if (ack && await ack.isVisible()) {
    await ack.click();
    await page.waitForTimeout(200);
  }
  await page.screenshot({ path: path.join(out, "pixel_tonight.png"), fullPage: false });
  await page.screenshot({ path: path.join(out, "pixel_tonight_full.png"), fullPage: true });
  const tape = await page.$("#desk-board");
  if (tape) await tape.screenshot({ path: path.join(out, "pixel_tape.png") });
  const hand = await page.$(".roster-col");
  if (hand) await hand.screenshot({ path: path.join(out, "pixel_hand.png") });
  const stamp = await page.$("#commandbar");
  if (stamp) await stamp.screenshot({ path: path.join(out, "pixel_stamp.png") });
  const fileBlk = await page.$(".ladder-col");
  if (fileBlk) await fileBlk.screenshot({ path: path.join(out, "pixel_file.png") });
  const themesBtn = await page.$('#screen-nav [data-screen="map"]');
  if (themesBtn) {
    await themesBtn.click();
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, "pixel_themes.png"), fullPage: false });
  }
  const wide = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: "light" });
  await wide.goto("file:///" + SATMAPS.replace(/\\/g, "/") + "/design/prototype/rts_game.html", { waitUntil: "load" });
  await wide.waitForSelector('body[data-ready="true"]', { timeout: 12000 });
  const ackW = await wide.$("#brief-ack");
  if (ackW && await ackW.isVisible()) { await ackW.click(); await wide.waitForTimeout(200); }
  await wide.screenshot({ path: path.join(out, "pixel_tonight_1080.png"), fullPage: false });
  const tBtn = await wide.$('#screen-nav [data-screen="map"]');
  if (tBtn) { await tBtn.click(); await wide.waitForTimeout(300); }
  await wide.screenshot({ path: path.join(out, "pixel_themes_1080.png"), fullPage: false });
  await wide.close();
  const nameBtn = await page.$('#screen-nav [data-screen="dossier"]');
  if (nameBtn) {
    await page.evaluate(() => {
      window.__RTS_API.setScreen("dossier");
      window.__RTS_STATE.pinned = "SANSERA";
      window.__RTS_API.setScreen("dossier");
    });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(out, "pixel_name.png"), fullPage: false });
    const pane = await page.$(".price-pane");
    if (pane) await pane.screenshot({ path: path.join(out, "pixel_ohlc.png") });
  }
  console.log(JSON.stringify({ errs, ready: true }));
  await browser.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
