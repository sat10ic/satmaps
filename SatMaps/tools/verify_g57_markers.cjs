// G57 verification: drawer reactor-surge history markers + corrected streaks.
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 160)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click(); } catch (e) {} }
  await p.waitForTimeout(1200);

  const payload = await p.evaluate(() => {
    const rows = DATA.rows || [];
    const withHist = rows.filter((r) => Array.isArray(r.reactorHist) && r.reactorHist.length);
    // streak consistency under the corrected 5.0 rule: any symbol with
    // reactorStreak >= 2 must itself be a surge today
    const bad = rows.filter((r) => (r.reactorStreak || 0) >= 2 && r.reactorSurge !== true).length;
    const streaks = {};
    rows.forEach((r) => { const s = r.reactorStreak || 0; streaks[s] = (streaks[s] || 0) + 1; });
    const surges = rows.filter((r) => r.reactorSurge === true).length;
    const histOk = withHist.every((r) => r.reactorHist.every((h) => Array.isArray(h) && h.length === 3 && typeof h[0] === "string" && typeof h[1] === "number" && "ADU".includes(h[2])));
    return { rows: rows.length, withHist: withHist.length, surges, bad, streaks, histOk,
             ex: withHist.slice(0, 2).map((r) => ({ s: r.s, n: r.reactorHist.length, first: r.reactorHist[0] })) };
  });

  // open a drawer for a symbol WITH history
  const dom = await p.evaluate(() => {
    const target = (DATA.rows || []).find((r) => Array.isArray(r.reactorHist) && r.reactorHist.length);
    if (!target) return { opened: false };
    openDrawer(target.s);
    const strip = document.getElementById("d-reactor-strip");
    if (!strip) return { opened: true, strip: false };
    const chips = [...strip.querySelectorAll(".reactor-chip")];
    return { opened: true, hidden: strip.hidden, chips: chips.length,
             first: chips[0] ? chips[0].textContent : null,
             ariaLabelled: strip.getAttribute("aria-label") || "",
             titleSample: chips[0] ? (chips[0].getAttribute("title") || "").slice(0, 80) : "" };
  });

  console.log(JSON.stringify({ payload, dom, errs }, null, 1));
  const pass = payload.rows > 2000 && payload.withHist > 0 && payload.histOk && payload.bad === 0
    && payload.surges > 0 && payload.surges < payload.rows * 0.2
    && dom.opened && !dom.hidden && dom.chips > 0 && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
