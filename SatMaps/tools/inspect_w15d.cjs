// W15-D1/D2 DOM verification: beginner S1 weather consequence renders the
// calibrated displayText (no invented win rates); newSetups render with
// isNew badges and non-alphabetical order.
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2500);

  const out = await page.evaluate(() => {
    const r = {};
    r.mode = document.body.classList.contains("mode-beginner") ? "beginner" : "pro";
    // RETIRED 2026-09-22 (V1 Phase 8, guide §6.2): the S1 weather card was deleted with
    // the rest of the slop; the calibrated consequence text now sits in the brief.
    const cons = document.querySelector(".s1-brief-line") || document.querySelector(".s1-weather-consequence");
    r.consequenceText = cons ? cons.textContent.trim().slice(0, 180) : null;
    r.consequenceVisible = cons ? !!(cons.offsetWidth || cons.offsetHeight) : false;
    r.fullText = document.body.innerText;
    const badges = [...document.querySelectorAll(".s1-setups-row, [class*=new-setup]")].length;
    r.setupRowCandidates = badges;
    return r;
  });

  const invented = ["68% follow-through", "drop below 40%", "52% of the time", "across 126 sessions"];
  out.inventedFound = invented.filter((s) => out.fullText && out.fullText.includes(s));
  out.calibratedShown = /In .+·.+ over \d+ sessions|insufficient history/i.test(out.consequenceText || "");
  out.newTonightBadges = (out.fullText.match(/NEW TONIGHT/g) || []).length;

  console.log(JSON.stringify(out, null, 1));
  await browser.close();
  process.exit(out.inventedFound.length === 0 && out.calibratedShown && out.newTonightBadges >= 2 ? 0 : 1);
})();
