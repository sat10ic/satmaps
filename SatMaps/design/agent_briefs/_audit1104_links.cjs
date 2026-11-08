// orchestrator audit 2026-11-04: interlink spot-check (filter pill + state panel + card WHY block). Read-only.
"use strict";
const path = require("path");
const { chromium } = require(path.join(__dirname, "..", "..", "..", "unidesk_terminal", "node_modules", "playwright"));
const OUT = path.join(__dirname, "..", "data", "rb_vision", "audit1104_links");
(async () => {
  require("fs").mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ headless: true });
  const p = await (await b.newContext({ viewport: { width: 1600, height: 1000 } })).newPage();
  const errs = []; p.on("pageerror", (e) => errs.push(String(e)));
  const shot = async (hash, name) => {
    await p.goto(`http://127.0.0.1:5198/#${hash}`, { waitUntil: "networkidle", timeout: 60000 });
    await p.waitForTimeout(2500);
    await p.screenshot({ path: path.join(OUT, name + ".png") });
    const txt = await p.evaluate(() => document.body.innerText);
    return txt;
  };
  const t1 = await shot("command?eng=SAKATA_SHAKEOUT_RECLAIM", "command_eng");
  console.log("filter pill text present:", /Showing:?\s*SAKATA|Shakeout reclaim/i.test(t1));
  const t2 = await shot("market?panel=state", "market_state_panel");
  console.log("state panel visible text:", /Which setups are on today/i.test(t2));
  // open the first row on the filtered COMMAND list and look for WHY IT FIRED
  await p.goto("http://127.0.0.1:5198/#command?eng=SAKATA_SHAKEOUT_RECLAIM", { waitUntil: "networkidle" });
  await p.waitForTimeout(2000);
  const row = await p.$("[data-sym], .cmd-row, tr[data-s]");
  if (row) { await row.click(); await p.waitForTimeout(2500); }
  await p.screenshot({ path: path.join(OUT, "card_after_click.png") });
  const t3 = await p.evaluate(() => document.body.innerText);
  console.log("row clicked:", !!row, "WHY IT FIRED present:", /why it fired/i.test(t3));
  console.log("page errors:", errs.length, errs.slice(0, 2));
  await b.close();
})();
