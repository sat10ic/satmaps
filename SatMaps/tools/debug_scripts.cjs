const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage();
  const errors = [];
  p.on("pageerror", (e) => {
    errors.push({ msg: String(e).slice(0, 200), stack: String(e.stack || "").slice(0, 200) });
  });
  await p.goto(file, { waitUntil: "domcontentloaded", timeout: 30000 }).catch(() => {});
  await p.waitForTimeout(2000);
  // check each script block individually
  const blocks = await p.evaluate(() => {
    return [...document.querySelectorAll("script")].map((s, i) => {
      try {
        new Function(s.textContent);
        return { idx: i, ok: true, len: s.textContent.length };
      } catch (e) {
        return { idx: i, ok: false, len: s.textContent.length, err: String(e).slice(0, 120) };
      }
    });
  });
  console.log(JSON.stringify({ errors, blocks }, null, 1));
  await b.close();
})();
