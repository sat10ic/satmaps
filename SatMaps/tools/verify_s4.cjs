// S4 direct verification with error capture
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(String(e).slice(0, 200)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const r1 = await p.evaluate(() => {
    try { setBeginnerStep("s4"); renderS4(); return "ok"; } catch (e) { return "ERR: " + String(e).slice(0, 220); }
  });
  await p.waitForTimeout(800);
  const res = await p.evaluate(() => ({
    onS4: !!document.getElementById("s4-heat"),
    stripShown: (() => { const s = document.querySelector(".s4-outcomes"); return !!(s && (s.offsetWidth || s.offsetHeight)); })(),
    stripText: (() => { const s = document.querySelector(".s4-outcomes"); return s ? s.textContent.replace(/\s+/g, " ").slice(0, 160) : null; })(),
    transChips: document.querySelectorAll(".trans-chip").length,
  }));
  let heat = null;
  try {
    await p.evaluate(() => {
      const boxes = [...document.querySelectorAll(".s4-check")].slice(0, 2);
      boxes.forEach((bx) => { bx.checked = true; bx.dispatchEvent(new Event("change", { bubbles: true })); });
    });
    await p.waitForTimeout(300);
    heat = await p.evaluate(() => { const h = document.getElementById("s4-heat"); return h ? h.textContent.replace(/\s+/g, " ").slice(0, 130) : "NO ELEMENT"; });
  } catch (e) { heat = "ERR " + String(e).slice(0, 120); }
  console.log(JSON.stringify({ r1, ...res, heat, pageErrors: errors }, null, 1));
  await b.close();
})();
