// U-wave verification: U1 outcomes strip + drawer family line, U2 heat, U3 flip
// consequence, U5 trans chips, U6 schema (build passed; corrupt dry-run separate).
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const out = {};

  out.u3 = await p.evaluate(() => {
    const el = document.getElementById("flip-consequence");
    return el ? { hidden: el.hidden, text: el.textContent.slice(0, 120) } : null;
  });
  out.u5 = await p.evaluate(() => ({
    payloadTrans: Object.values(window.DATA.rows && window.DATA.rows.data ? {} : {}).length || undefined,
    goneCount: (window.DATA.transitionsGone || []).length,
  }));
  out.u1payload = await p.evaluate(() => {
    const o = window.DATA.outcomes || {};
    return { insufficient: o.insufficient, last20: o.last20, display: (o.displayText || "").slice(0, 110), families: Object.keys(o.families || {}).length };
  });

  // beginner S4: strip + heat + trans chips
  await p.evaluate(() => { const b = document.getElementById("btn-mode-beginner"); if (b) b.click(); });
  await p.waitForTimeout(1200);
  const next3 = await p.$("#btn-b-next");
  for (let i = 0; i < 3 && next3; i++) { try { await next3.click(); await p.waitForTimeout(700); } catch (e) {} }
  out.s4 = await p.evaluate(() => {
    const strip = document.querySelector(".s4-outcomes");
    const heat = document.getElementById("s4-heat");
    const chips = document.querySelectorAll(".trans-chip").length;
    return { stripShown: !!(strip && (strip.offsetWidth || strip.offsetHeight)),
             stripText: strip ? strip.textContent.replace(/\s+/g, " ").slice(0, 130) : null,
             heatText: heat ? heat.textContent.slice(0, 50) : null,
             transChips: chips };
  });

  // U2: tick two checkboxes -> heat computes
  await p.evaluate(() => {
    const boxes = [...document.querySelectorAll(".s4-check")].slice(0, 2);
    boxes.forEach((bx) => { bx.checked = true; bx.dispatchEvent(new Event("change", { bubbles: true })); });
  });
  await p.waitForTimeout(400);
  out.u2 = await p.evaluate(() => {
    const heat = document.getElementById("s4-heat");
    return (heat ? heat.textContent : "").replace(/\s+/g, " ").slice(0, 120);
  });

  // U1 drawer family line on a with-base, gate-passing name
  await p.evaluate(() => {
    for (const row of window.DATA.rows) {
      if (row.baseHi && row.px && !row.etf) {
        const g = evaluateStockGates(row);
        if (!(g.enabled && !g.passed)) { openDrawer(row.s); break; }
      }
    }
  });
  await p.waitForTimeout(700);
  out.u1drawer = await p.evaluate(() => {
    const n = document.getElementById("tp-family-note");
    return { shown: n && n.style.display !== "none", text: n ? n.textContent.slice(0, 110) : null };
  });

  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
