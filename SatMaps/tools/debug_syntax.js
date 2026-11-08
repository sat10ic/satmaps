const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage();
  p.on("pageerror", (e) => console.log("PAGE ERROR:", String(e).slice(0, 300)));
  p.on("console", (m) => { if (m.type() === "error") console.log("CONSOLE ERROR:", m.text().slice(0, 300)); });
  await p.goto(file, { waitUntil: "load", timeout: 30000 });
  await p.waitForTimeout(2000);
  // find the exact script block with the error
  const scripts = await p.evaluate(() => {
    return [...document.querySelectorAll("script")].map((s, i) => ({
      idx: i,
      len: s.textContent.length,
      head: s.textContent.slice(0, 60),
    }));
  });
  console.log(JSON.stringify(scripts, null, 1));
  await b.close();
})();
