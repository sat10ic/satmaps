/* tools/test_positions_today.cjs — Check Step 6: 2 synthetic positions show correct actions on TODAY */
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));
  page.on("console", (m) => { if (m.type() === "error") pageErrors.push("console.error: " + m.text()); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(2000);

  const res = await page.evaluate(() => {
    localStorage.removeItem("satmaps_journal_v1");
    window.DATA = window.DATA || {};
    window.DATA.journal = {
      open: [
        {
          sym: "TEST_STOP",
          entry: 100,
          stop: 95,
          shares: 10,
          nextAction: "Stop hit at ₹95.00 — exit if not already done",
          ruleNum: 1
        },
        {
          sym: "TEST_HOLD",
          entry: 100,
          stop: 90,
          shares: 20,
          nextAction: "Hold — nothing to do (openR +0.6R, day 2)",
          ruleNum: 7
        }
      ],
      closed: []
    };
    if (typeof window.renderToday === "function") {
      window.renderToday(document.getElementById("today"));
    }
    const mRows = [...document.querySelectorAll("#today .today-m-row")].map((e) => (e.innerText || "").trim());
    const m0 = (document.querySelector("[data-el=M0]") || {}).innerText || "";
    return { m0, mRows, openCount: window.DATA.journal.open.length };
  });

  console.log("Synthetic positions probe result:", JSON.stringify(res, null, 2));

  let failed = false;
  if (!res.m0.includes("2 open")) {
    console.error("FAIL: M0 does not reflect 2 open positions:", res.m0);
    failed = true;
  }
  if (res.mRows.length !== 2) {
    console.error("FAIL: expected 2 M-rows, got:", res.mRows.length);
    failed = true;
  }
  if (!res.mRows[0] || !res.mRows[0].includes("Stop hit at ₹95.00")) {
    console.error("FAIL: row 0 does not show rule 1 action:", res.mRows[0]);
    failed = true;
  }
  if (!res.mRows[1] || !res.mRows[1].includes("Hold — nothing to do")) {
    console.error("FAIL: row 1 does not show rule 7 action:", res.mRows[1]);
    failed = true;
  }
  if (pageErrors.length > 0) {
    console.error("FAIL: page errors during test:", pageErrors);
    failed = true;
  }

  await browser.close();
  if (failed) {
    process.exit(1);
  }
  console.log("PASS: Step 6 synthetic journal shows 2 correct actions on TODAY");
  process.exit(0);
})();
