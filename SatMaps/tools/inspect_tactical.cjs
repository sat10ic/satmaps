const { chromium } = require("playwright");

const [url, out] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1050 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto(url);
  await page.waitForTimeout(500);
  // W15: beginner is the default landing — legacy tool asserts the pro cockpit
  try { const pm = await page.$("#btn-mode-pro"); if (pm) { await pm.click(); await page.waitForTimeout(800); } } catch (e) {}

  // 1. Report Cards
  const cardsInfo = await page.evaluate(() => ({
    mode: document.getElementById("modestatus")?.textContent ?? "",
    cardsCount: document.querySelectorAll(".card").length,
    chipsCount: document.querySelectorAll(".chip").length,
  }));
  console.log(`[cards] mode="${cardsInfo.mode}" cards=${cardsInfo.cardsCount} chips=${cardsInfo.chipsCount}`);

  // 2. Report Scatter (Bubbles)
  await page.click('.viewmodes button[data-view="bubbles"]');
  await page.waitForTimeout(300);
  const bubblesInfo = await page.evaluate(() => ({
    mode: document.getElementById("modestatus")?.textContent ?? "",
    shown: getComputedStyle(document.getElementById("bubblewrap")).display !== "none",
  }));
  console.log(`[bubbles] mode="${bubblesInfo.mode}" shown=${bubblesInfo.shown}`);

  // 3. Report RRG
  await page.click('.viewmodes button[data-view="rrg"]');
  await page.waitForTimeout(300);
  const rrgInfo = await page.evaluate(() => ({
    mode: document.getElementById("modestatus")?.textContent ?? "",
    shown: getComputedStyle(document.getElementById("rrgwrap")).display !== "none",
    rows: document.querySelectorAll("#rrgtable tbody tr").length,
  }));
  console.log(`[rrg] mode="${rrgInfo.mode}" shown=${rrgInfo.shown} rows=${rrgInfo.rows}`);

  // 4. Report Tactical Radar
  await page.click('.viewmodes button[data-view="radar"]');
  await page.waitForTimeout(400);
  const radarInfo = await page.evaluate(() => ({
    mode: document.getElementById("modestatus")?.textContent ?? "",
    shown: getComputedStyle(document.getElementById("radarwrap")).display !== "none",
    epCount: document.getElementById("badge-ep")?.textContent,
    ipoCount: document.getElementById("badge-ipo")?.textContent,
    pullbackCount: document.getElementById("badge-pullback")?.textContent,
    squeezeCount: document.getElementById("badge-squeeze")?.textContent,
    firstEpCard: document.querySelector("#cards-ep .radar-card .radar-card-sym")?.textContent,
    firstIpoCard: document.querySelector("#cards-ipo .radar-card .radar-card-sym")?.textContent,
    firstPbCard: document.querySelector("#cards-pullback .radar-card .radar-card-sym")?.textContent,
  }));
  console.log(`[radar] mode="${radarInfo.mode}" shown=${radarInfo.shown}`);
  console.log(`        EP=${radarInfo.epCount} (1st: ${radarInfo.firstEpCard}) | IPO=${radarInfo.ipoCount} (1st: ${radarInfo.firstIpoCard}) | Pullback=${radarInfo.pullbackCount} (1st: ${radarInfo.firstPbCard}) | Squeeze=${radarInfo.squeezeCount}`);

  // 5. Test clicking a Radar Card to open Dossier Drawer and render LuxAlgo chart
  console.log("[radar-click] Clicking first EP card to test drawer & LuxAlgo chart...");
  await page.click("#cards-ep .radar-card:first-child");
  await page.waitForTimeout(500);

  const drawerInfo = await page.evaluate(() => {
    const d = document.getElementById("drawer");
    const chartCanvas = document.querySelector("#lux-chart-container canvas");
    return {
      isOpen: d.classList.contains("open"),
      symbol: document.getElementById("d-symbol")?.textContent,
      pivot: document.getElementById("tp-pivot")?.textContent,
      stop: document.getElementById("tp-stop")?.textContent,
      target: document.getElementById("tp-target")?.textContent,
      canvasW: chartCanvas?.width,
      canvasH: chartCanvas?.height,
      ohlcHeader: document.getElementById("lux-ohlc")?.textContent ?? "(lightweight-charts render)",
    };
  });
  console.log(`[drawer] open=${drawerInfo.isOpen} symbol=${drawerInfo.symbol}`);
  console.log(`         Trade Plan -> Pivot: ${drawerInfo.pivot} | Stop: ${drawerInfo.stop} | Target: ${drawerInfo.target}`);
  console.log(`         LuxAlgo Canvas -> ${drawerInfo.canvasW}x${drawerInfo.canvasH} | OHLC: ${drawerInfo.ohlcHeader}`);

  if (out) {
    await page.screenshot({ path: out });
    console.log(`captured screenshot: ${out}`);
  }

  console.log(`console errors: ${errors.length ? errors.join(" ; ") : "none"}`);
  await browser.close();
})();
