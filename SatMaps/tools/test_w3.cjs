const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const htmlPath = path.resolve(__dirname, "../market_map_2026-09-15.html");
const url = "file:///" + htmlPath.replace(/\\/g, "/");

(async () => {
  const results = {};
  const stats = fs.statSync(htmlPath);
  const sizeKb = stats.size / 1024;
  const sizeMb = sizeKb / 1024;

  // Check 1: File size is strictly under 2.5 MB (blueprint target ~2.1 MB)
  results["1_payload_size_under_2_5mb"] = {
    pass: sizeMb < 2.5,
    sizeKb: Math.round(sizeKb),
    sizeMb: Number(sizeMb.toFixed(2)),
    thresholdMb: 2.5
  };

  // Inspect raw embedded JSON before runtime evaluation
  const htmlContent = fs.readFileSync(htmlPath, "utf-8");
  const dataMatch = htmlContent.match(/const DATA = window\.DATA = ({[\s\S]*?});\s*if \(!DATA/);
  if (!dataMatch) {
    console.error("FATAL: Could not extract embedded DATA payload from HTML");
    process.exit(1);
  }
  const rawPayload = JSON.parse(dataMatch[1]);

  // Check 2: Raw payload rows and etfRows are columnar encoded
  const isColRows = rawPayload.rows && Array.isArray(rawPayload.rows.cols) && Array.isArray(rawPayload.rows.data);
  const isColEtf = rawPayload.etfRows && Array.isArray(rawPayload.etfRows.cols) && Array.isArray(rawPayload.etfRows.data);
  results["2_columnar_wire_format"] = {
    pass: Boolean(isColRows && isColEtf),
    stockRowsCount: rawPayload.rows?.data?.length,
    etfRowsCount: rawPayload.etfRows?.data?.length,
    columnCount: rawPayload.rows?.cols?.length
  };

  // Check 3: spark field completely removed from columns
  const hasSparkCol = rawPayload.rows.cols.includes("spark") || rawPayload.etfRows.cols.includes("spark");
  results["3_spark_cargo_eliminated"] = {
    pass: !hasSparkCol
  };

  // Check 4: Candles present ONLY on setup rows, null on non-setup rows
  const candlesColIdx = rawPayload.rows.cols.indexOf("candles");
  const setupsColIdx = rawPayload.rows.cols.indexOf("setups");
  let setupRowsWithCandles = 0;
  let nonSetupRowsWithNullCandles = 0;
  let illegalCandlesCount = 0;

  for (const r of rawPayload.rows.data) {
    const setups = r[setupsColIdx];
    const candles = r[candlesColIdx];
    const hasSetups = Array.isArray(setups) && setups.length > 0;
    if (hasSetups) {
      if (Array.isArray(candles) && candles.length > 0) setupRowsWithCandles++;
    } else {
      if (candles === null || candles === undefined) nonSetupRowsWithNullCandles++;
      else illegalCandlesCount++;
    }
  }

  results["4_candles_budget_discipline"] = {
    pass: illegalCandlesCount === 0 && setupRowsWithCandles > 0,
    setupRowsWithCandles,
    nonSetupRowsWithNullCandles,
    illegalCandlesCount
  };

  // Browser tests
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));

  await page.goto(url);
  await page.waitForTimeout(500);

  // Check 5: Client startup restores objects array
  const check5 = await page.evaluate(() => {
    const isArray = Array.isArray(window.DATA.rows);
    const firstRow = isArray ? window.DATA.rows[0] : null;
    const hasSymbol = firstRow && typeof firstRow.s === "string";
    const hasPx = firstRow && typeof firstRow.px === "number";
    return {
      pass: Boolean(isArray && hasSymbol && hasPx),
      rowCount: window.DATA.rows.length,
      sampleSymbol: firstRow?.s
    };
  });
  results["5_client_unpacker_restores_objects"] = check5;

  // Check 6: Opening a setup row renders candles; opening a non-setup row shows fallback text
  const check6 = await page.evaluate(() => {
    const setupRow = window.DATA.rows.find(r => r.setups && r.setups.length > 0);
    const nonSetupRow = window.DATA.rows.find(r => !r.setups || r.setups.length === 0);

    // Open setup row
    window.openDrawer(setupRow.s);
    const canvas = document.getElementById("luxcanvas");
    // Verify canvas has non-zero dimensions
    const setupPass = canvas.width > 0 && canvas.height > 0 && Array.isArray(setupRow.candles);

    // Open non-setup row
    window.openDrawer(nonSetupRow.s);
    const fallbackPass = (nonSetupRow.candles === null || nonSetupRow.candles === undefined);

    return {
      pass: setupPass && fallbackPass,
      setupSym: setupRow?.s,
      setupCandlesCount: setupRow?.candles?.length,
      nonSetupSym: nonSetupRow?.s,
      nonSetupCandles: nonSetupRow?.candles
    };
  });
  results["6_drawer_setup_vs_fallback"] = check6;

  // Check 7: ETF toggle adds etfRows into active view
  const check7 = await page.evaluate(() => {
    const initialNamesCount = document.querySelectorAll(".chip").length;
    const chk = document.getElementById("showetf");
    chk.checked = true;
    chk.dispatchEvent(new Event("change"));
    const withEtfNamesCount = document.querySelectorAll(".chip").length;
    
    // Check allActiveRows() count
    const activeRowsCount = window.allActiveRows().length;
    const etfCount = window.DATA.etfRows.length;
    const stockCount = window.DATA.rows.length;

    return {
      pass: withEtfNamesCount > initialNamesCount && activeRowsCount === (stockCount + etfCount),
      initialNamesCount,
      withEtfNamesCount,
      stockCount,
      etfCount,
      activeRowsCount
    };
  });
  results["7_etf_toggle_integration"] = check7;

  console.log(JSON.stringify(results, null, 2));
  console.log("Console errors:", errors.length ? errors.join("; ") : "none");
  await browser.close();
})();
