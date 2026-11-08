// G58 verification: accumulation composite — streak>=3 inside forming base.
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
    const tagged = rows.filter((r) => r.setups && r.setups.includes("ACCUM_IN_BASE"));
    const invariants = tagged.every((r) => r.accum && r.accum.streak >= 3 && r.stage === "forming"
      && r.lc && r.accum.medScore != null);
    const spikyNotTagged = rows.filter((r) => r.reactorSurge === true && (r.reactorStreak || 1) < 3
      && r.setups && r.setups.includes("ACCUM_IN_BASE")).length;
    return { rows: rows.length, tagged: tagged.length, invariants, spikyNotTagged,
             ex: tagged.slice(0, 3).map((r) => ({ s: r.s, streak: r.accum.streak, med: r.accum.medScore,
                                                   pct: r.accum.pctToPivot, adr: r.accum.adrToPivot })) };
  });

  // DOM: drawer for a tagged symbol shows the summary chip
  const dom = await p.evaluate(() => {
    const target = (DATA.rows || []).find((r) => r.accum);
    if (!target) return { opened: false };
    openDrawer(target.s);
    const chip = [...document.querySelectorAll("#d-reactor-strip .reactor-chip")]
      .find((c) => /ACCUM \d+D IN BASE/.test(c.textContent || ""));
    return { opened: true, chipText: chip ? chip.textContent : null,
             chipTitle: chip ? (chip.getAttribute("title") || "").slice(0, 90) : null };
  });

  console.log(JSON.stringify({ payload, dom, errs }, null, 1));
  const pass = payload.rows > 2000 && payload.invariants && payload.spikyNotTagged === 0
    && dom.opened && dom.chipText && /ACCUM \d+D IN BASE/.test(dom.chipText) && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
