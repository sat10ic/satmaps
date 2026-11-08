// Capture the map at a named card, so a specific bucket can be reviewed without
// scrolling the whole 13k-pixel page by hand. Also drives the period switch, so
// each view mode can be verified rather than assumed.
const { chromium } = require("playwright");

const [url, sub, out, period, inset] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  await page.goto(url);
  await page.waitForTimeout(400);
  if (period && period !== "-") {
    await page.click(`.modes button[data-period="${period}"]`);
    await page.waitForTimeout(250);
  }
  if (inset === "inset") {
    await page.check("#inset");
    await page.waitForTimeout(250);
  }
  if (sub && sub !== "-") {
    await page.evaluate((name) => {
      const cards = [...document.querySelectorAll(".card")];
      const target = cards.find((c) => c.dataset.sub === name);
      if (target) {
        target.scrollIntoView({ block: "start" });
        // the header is sticky, so nudge up to keep the card's own header visible
        window.scrollBy(0, -56);
      }
    }, sub);
    await page.waitForTimeout(300);
  }
  await page.screenshot({ path: out });
  await browser.close();
  console.log(`captured ${out}`);
})();
