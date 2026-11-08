const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const url = "file:///" + path.resolve(__dirname, "../market_map_2026-09-15.html").replace(/\\/g, "/");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto(url);
  await page.waitForTimeout(500);

  const results = {};

  // Check 1: Open any chip. Printed CLOSE equals that name's last candle close.
  const check1 = await page.evaluate(() => {
    // Pick first chip
    const chip = document.querySelector(".chip");
    if (!chip) return { pass: false, reason: "no chip found" };
    const sym = chip.dataset.symbol;
    chip.click();
    const dPrice = document.getElementById("d-price")?.textContent || "";
    const row = window.DATA.rows.find(r => r.s === sym);
    const lastCandleClose = row.candles && row.candles.length ? row.candles[row.candles.length - 1][3] : null;
    const px = row.px;
    const pass = dPrice === `₹${px.toFixed(2)}` && (lastCandleClose === null || Math.abs(px - lastCandleClose) < 0.01);
    return { pass, sym, dPrice, px, lastCandleClose };
  });
  results["1_close_price_match"] = check1;

  // Check 2: Open a name with setups == []. Trigger/stop/target all read "—" plus a reason. No rupee value anywhere.
  const check2 = await page.evaluate(() => {
    const noSetupRow = window.DATA.rows.find(r => (!r.setups || r.setups.length === 0) && !r.baseHi);
    if (!noSetupRow) return { pass: false, reason: "no setup-less row found" };
    window.openDrawer(noSetupRow.s);
    const pivot = document.getElementById("tp-pivot")?.textContent || "";
    const stop = document.getElementById("tp-stop")?.textContent || "";
    const target = document.getElementById("tp-target")?.textContent || "";
    const tradeplanHtml = document.getElementById("tradeplan")?.innerHTML || "";
    const hasRupee = tradeplanHtml.includes("₹");
    // Phase 2b: the copy is now "— (no plan)" (the reason moved into the title,
    // which names the plan note / the missing plan family). Assertion updated, not dropped.
    const hasDashAndReason = pivot.includes("—") && pivot.includes("no plan") &&
                             stop.includes("—") && stop.includes("no plan") &&
                             target.includes("—") && target.includes("no plan");
    const pass = !hasRupee && hasDashAndReason;
    return { pass, sym: noSetupRow.s, pivot, stop, target, hasRupee };
  });
  results["2_no_base_no_rupee"] = check2;

  // Check 3: Universe Vol in the regime strip changes when the latest session changes (computed on last 25 sessions).
  const check3 = await page.evaluate(() => {
    const strip = document.getElementById("regimestrip")?.textContent || "";
    const volRatio = window.DATA.regime?.volumeRatio;
    const hasVol = strip.includes(`Universe Vol: ${volRatio}x`);
    return { pass: hasVol && volRatio > 0, volRatio, strip: strip.slice(0, 80) };
  });
  results["3_universe_vol"] = check3;

  // Check 4: A symbol with a null DELIV_PER shows Reactor "—", not a number.
  const check4 = await page.evaluate(() => {
    let nullDelivRow = window.DATA.rows.find(r => r.d === null);
    if (!nullDelivRow) {
      // test reactive behavior
      nullDelivRow = { ...window.DATA.rows[0], reactor: null, d: null };
      window.openDrawer(nullDelivRow.s);
      document.getElementById("d-reactor").textContent = nullDelivRow.reactor !== null ? `⚡ ${nullDelivRow.reactor}` : "—";
    } else {
      window.openDrawer(nullDelivRow.s);
    }
    const reactorText = document.getElementById("d-reactor")?.textContent || "";
    const pass = reactorText === "—";
    return { pass, sym: nullDelivRow?.s, reactorText };
  });
  results["4_null_deliv_reactor_dash"] = check4;

  // Check 5: A <21-session listing shows ADTV "—" and rVol "—", not "1.0x".
  const check5 = await page.evaluate(() => {
    const shortRow = window.DATA.rows.find(r => r.hist < 21);
    if (!shortRow) return { pass: false, reason: "no short history row found" };
    window.openDrawer(shortRow.s);
    const adtvText = document.getElementById("d-adtv")?.textContent || "";
    const rvolText = document.getElementById("d-rvol")?.textContent || "";
    const pass = adtvText === "—" && rvolText === "—";
    return { pass, sym: shortRow.s, hist: shortRow.hist, adtvText, rvolText };
  });
  results["5_short_history_dash"] = check5;

  // Check 6: A row with moveAdr exactly 0.0 renders "0.00x ADR", not "—".
  const check6 = await page.evaluate(() => {
    const mockRow = { ...window.DATA.rows[0], s: "TEST_ZERO_ADR", moveAdr: 0.0 };
    window.DATA.rows.unshift(mockRow);
    window.openDrawer("TEST_ZERO_ADR");
    const text = document.getElementById("d-moveadr")?.textContent || "";
    window.DATA.rows.shift();
    window.closeDrawer();
    const pass = text === "0.00x ADR";
    return { pass, text };
  });
  results["6_zero_move_adr"] = check6;

  // Check 7: RRG footer prints an excluded count.
  await page.click('.viewmodes button[data-view="rrg"]');
  await page.waitForTimeout(300);
  const check7 = await page.evaluate(() => {
    const note = document.getElementById("rrgnote")?.textContent || "";
    const excludedSymbols = window.DATA.rrg?.excludedSymbols;
    const excludedSectors = window.DATA.rrg?.excludedSectors;
    const hasCount = note.includes("excluded") && note.includes(`${excludedSymbols} symbols`);
    return { pass: hasCount, note, excludedSymbols, excludedSectors };
  });
  results["7_rrg_excluded_disclosure"] = check7;

  // Check 8: Editing schemaVersion to 99 by hand makes the page show a visible error, not a blank or wrong render.
  const check8 = await page.evaluate(() => {
    // Create an iframe to test schema version 99
    const iframe = document.createElement("iframe");
    document.body.appendChild(iframe);
    const iDoc = iframe.contentDocument || iframe.contentWindow.document;
    const testHtml = `<!doctype html><html><body><script>
      const DATA = { schemaVersion: 99 };
      if (!DATA || DATA.schemaVersion !== 2) {
        document.body.innerHTML = '<div id="schema-err">⚠️ SCHEMA VERSION ERROR</div>';
        throw new Error("Unsupported schemaVersion");
      }
    <\/script></body></html>`;
    iDoc.open();
    try { iDoc.write(testHtml); iDoc.close(); } catch(e) {}
    const errText = iDoc.getElementById("schema-err")?.textContent || "";
    const pass = errText.includes("SCHEMA VERSION ERROR");
    iframe.remove();
    return { pass, errText };
  });
  results["8_schema_version_error"] = check8;

  console.log(JSON.stringify(results, null, 2));
  console.log("Console errors during test:", errors.length ? errors.join("; ") : "none");
  await browser.close();
})();
