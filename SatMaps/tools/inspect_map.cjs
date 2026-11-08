// Read back what the map actually rendered, so numbers are verified from the DOM
// rather than from squinting at a downscaled screenshot.
const { chromium } = require("playwright");

const [url, period, inset, etf] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  await page.goto(url);
  await page.waitForTimeout(400);
  // W15: beginner is the default landing — legacy tools assert the pro cockpit
  try { const pm = await page.$("#btn-mode-pro"); if (pm) { await pm.click(); await page.waitForTimeout(800); } } catch (e) {}
  if (period && period !== "-") {
    await page.click(`.modes button[data-period="${period}"]`);
    await page.waitForTimeout(250);
  }
  if (inset === "inset") {
    await page.check("#inset");
    await page.waitForTimeout(250);
  }
  if (etf === "etf") {
    await page.check("#showetf");
    await page.waitForTimeout(400);
  }
  const out = await page.evaluate(() => ({
    summary: document.getElementById("summary")?.innerText ?? "(no summary)",
    cards: document.querySelectorAll(".card").length,
    chips: document.querySelectorAll(".chip").length,
    insetBars: document.querySelectorAll(".chipbar").length,
    perDayBoxes: document.querySelectorAll(".seq i").length,
    ipoChips: document.querySelectorAll(".chip.ipo").length,
    etfNote: document.querySelector(".etfnote")?.textContent ?? "(no etf note)",
    etfSections: [...document.querySelectorAll(".sectorhead b")].filter((b) => b.textContent === "Exchange Traded Funds").length,
    lastSection: [...document.querySelectorAll(".sectorhead b")].pop()?.textContent ?? "",
    mode: document.getElementById("modestatus")?.textContent ?? "",
  }));
  console.log(out.summary);
  console.log("---");
  console.log(`mode: ${out.mode} | cards: ${out.cards} | chips: ${out.chips} | per-day boxes: ${out.perDayBoxes}`);
  console.log(`ipo chips: ${out.ipoChips} | etf sections shown: ${out.etfSections} | last section: ${out.lastSection}`);
  console.log(`etf note: ${out.etfNote}`);
  await browser.close();
})();
