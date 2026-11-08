const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage();
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  p.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE: " + m.text().slice(0, 200)); });
  await p.goto(file, { waitUntil: "load", timeout: 30000 });
  await p.waitForTimeout(3000);
  const r = await p.evaluate(() => ({
    hasDATA: typeof DATA !== "undefined",
    keys: typeof DATA !== "undefined" ? Object.keys(DATA).slice(0, 12) : null,
    confSample: (() => {
      try {
        const rows = DATA.rows;
        const ci = rows.cols.indexOf("confidence");
        if (ci < 0) return "no confidence col";
        return rows.data.slice(0, 3).map((r) => r[ci]);
      } catch (e) { return "ERR: " + e.message; }
    })(),
  }));
  console.log(JSON.stringify({ ...r, errs }, null, 1));
  await b.close();
})();
