// Verify every map view from the DOM (not from screenshots) and capture the RRG.
// Reports: which containers are visible, canvas sizes, breadth tile count, the RRG
// note, and any page error — a broken canvas is caught here rather than by eye.
const { chromium } = require("playwright");

const [url, out] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto(url);
  await page.waitForTimeout(500);
  // W15: beginner is the default landing — legacy tool asserts the pro cockpit
  try { const pm = await page.$("#btn-mode-pro"); if (pm) { await pm.click(); await page.waitForTimeout(800); } } catch (e) {}

  const report = async (label) => {
    const info = await page.evaluate(() => ({
      mode: document.getElementById("modestatus")?.textContent ?? "",
      mapShown: getComputedStyle(document.getElementById("map")).display !== "none",
      bubblesShown: getComputedStyle(document.getElementById("bubblewrap")).display !== "none",
      rrgShown: getComputedStyle(document.getElementById("rrgwrap")).display !== "none",
      breadthShown: getComputedStyle(document.getElementById("breadthpanel")).display !== "none",
      rrgW: document.getElementById("rrg")?.width ?? 0,
      tiles: document.querySelectorAll(".btile").length,
      rrgNote: (document.getElementById("rrgnote")?.textContent ?? "").slice(0, 110),
      breadthFirst: [...document.querySelectorAll(".btile")].slice(0, 3)
        .map((t) => `${t.dataset.metric}=${t.querySelector(".bt-val")?.textContent}`).join(" "),
    }));
    console.log(`[${label}] mode="${info.mode}" cards=${info.mapShown} bubbles=${info.bubblesShown} rrg=${info.rrgShown} breadth=${info.breadthShown}`);
    console.log(`        tiles=${info.tiles} ${info.breadthFirst}`);
    if (info.rrgShown) console.log(`        rrg canvas ${info.rrgW}px · ${info.rrgNote}`);
  };

  await report("cards");
  await page.click('.viewmodes button[data-view="bubbles"]');
  await page.waitForTimeout(400);
  await report("bubbles");
  await page.click('.viewmodes button[data-view="rrg"]');
  await page.waitForTimeout(600);
  await report("rrg");
  await page.screenshot({ path: out });
  console.log(`captured ${out}`);
  console.log(`errors: ${errors.length ? errors.join(" ; ") : "none"}`);
  await browser.close();
})();
