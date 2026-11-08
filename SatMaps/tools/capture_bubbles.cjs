// Open the map, switch to the bubble view (optionally with a filter/period), and
// capture it — plus report any page error, so a broken canvas is caught here
// rather than by eye.
const { chromium } = require("playwright");

const [url, out, period, sector] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto(url);
  await page.waitForTimeout(400);
  if (period && period !== "-") {
    await page.click(`.modes button[data-period="${period}"]`);
    await page.waitForTimeout(200);
  }
  await page.click('.viewmodes button[data-view="bubbles"]');
  await page.waitForTimeout(300);
  if (sector && sector !== "-") {
    await page.selectOption("#filter-sector", sector);
    await page.waitForTimeout(400);
  }
  const info = await page.evaluate(() => ({
    mode: document.getElementById("modestatus")?.textContent ?? "",
    width: document.getElementById("bubbles")?.width ?? 0,
    height: document.getElementById("bubbles")?.height ?? 0,
    summaryFirst: (document.getElementById("summary")?.innerText ?? "").split("\n").slice(0, 2).join(" | "),
  }));
  await page.screenshot({ path: out });
  console.log(`captured ${out}`);
  console.log(`mode: ${info.mode} | canvas ${info.width}x${info.height}`);
  console.log(`summary: ${info.summaryFirst}`);
  console.log(`errors: ${errors.length ? errors.join(" ; ") : "none"}`);
  await browser.close();
})();
