// Full pro-mode interaction audit: window buttons, expanders, theme pills,
// drill-down clear — the owner's three reported bugs + regression sweep.
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click({ timeout: 5000 }); } catch (e) { errs.push("pro btn: " + String(e).slice(0, 80)); } }
  await p.waitForTimeout(1500);

  const out = {};

  // 1. window buttons: click 5D -> STATE.period 5 + label updates
  await p.evaluate(() => {
    const btn = [...document.querySelectorAll(".modes button[data-period]")].find((x) => x.dataset.period === "5");
    btn.click();
  });
  await p.waitForTimeout(800);
  out.window5d = await p.evaluate(() => ({
    period: STATE.period,
    label: (document.getElementById("window-label") || {}).textContent || "",
    onClass: [...document.querySelectorAll(".modes button[data-period]")].find((x) => x.dataset.period === "5").className,
  }));
  // back to today
  await p.evaluate(() => [...document.querySelectorAll(".modes button[data-period]")].find((x) => x.dataset.period === "1").click());
  await p.waitForTimeout(500);

  // 2. breadth expander in pro mode
  out.breadth = await p.evaluate(() => {
    const bp = document.getElementById("breadthpanel");
    const disp = getComputedStyle(bp).display;
    bp.open = true;
    renderBreadth();
    const tiles = document.querySelectorAll("#btiles .btile").length;
    bp.open = false;
    return { disp, tilesWhenOpen: tiles };
  });

  // 3. tape-more details
  out.tapeMore = await p.evaluate(() => {
    const tm = document.getElementById("tape-more");
    if (!tm) return { found: false };
    tm.open = true;
    return { found: true, open: tm.open, disp: getComputedStyle(tm).display };
  });

  // 4. theme pill click scrolls to card (cards view)
  const pillTest = await p.evaluate(() => {
    const pillEl = document.querySelector(".themepill[data-target]");
    if (!pillEl) return { pill: false };
    const targetId = pillEl.getAttribute("data-target");
    return { pill: true, targetId, cardExists: !!document.getElementById(targetId) };
  });
  out.pill = pillTest;
  if (pillTest.pill && pillTest.cardExists) {
    const y0 = await p.evaluate(() => window.scrollY);
    await p.evaluate(() => document.querySelector(".themepill[data-target]").click());
    await p.waitForTimeout(1200);
    const y1 = await p.evaluate(() => window.scrollY);
    out.pillScrolled = { y0, y1, moved: Math.abs(y1 - y0) > 40 };
  }

  // 5. matrix drill-down -> clear bar appears -> clear restores full map
  await p.evaluate(() => {
    const btn = [...document.querySelectorAll(".viewmodes button[data-view]")].find((x) => x.dataset.view === "matrix");
    btn.click();
  });
  await p.waitForTimeout(1200);
  await p.evaluate(() => {
    const tr = document.querySelector("#matrix-tbody tr");
    tr.click();
  });
  await p.waitForTimeout(1200);
  out.drilled = await p.evaluate(() => ({
    view: STATE.view,
    industry: STATE.industry,
    sector: STATE.sector,
    bar: !!document.querySelector(".focus-clear-bar"),
    sections: document.querySelectorAll("section.sector").length,
  }));
  await p.evaluate(() => {
    const btn = document.querySelector(".focus-clear-btn");
    if (btn) btn.click();
  });
  await p.waitForTimeout(1200);
  out.cleared = await p.evaluate(() => ({
    industry: STATE.industry,
    sector: STATE.sector,
    bar: !!document.querySelector(".focus-clear-bar"),
    sections: document.querySelectorAll("section.sector").length,
  }));

  console.log(JSON.stringify({ out, errs: errs.slice(0, 8) }, null, 1));
  const pass = out.window5d.period === 5 && /5 sessions/.test(out.window5d.label)
    && out.breadth.tilesWhenOpen >= 10 && out.pill.pill
    && (!out.pillScrolled || out.pillScrolled.moved)
    && out.drilled.bar && out.drilled.sections <= 2
    && out.cleared.sections > out.drilled.sections && !out.cleared.bar && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
