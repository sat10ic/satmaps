const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto(file, { waitUntil: "domcontentloaded", timeout: 30000 }).catch(() => {});
  await p.waitForTimeout(2000);
  const content = await p.evaluate(() => {
    const scripts = [...document.querySelectorAll("script")];
    return scripts[4] ? scripts[4].textContent : null;
  });
  if (content) {
    fs.writeFileSync(path.resolve("views/launch_audit/block4.js"), content);
    console.log(`wrote block4.js: ${content.length} chars`);
  } else {
    console.log("block 4 not found");
  }
  await b.close();
})();
