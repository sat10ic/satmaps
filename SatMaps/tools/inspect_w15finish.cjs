// W15 finisher verification: C2, C3, D3/D5, D6, D7, E6, E7, B2, B3, E9/E13/E15, D9, F3.
const { chromium } = require("playwright");
const path = require("path");

(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2500);
  const out = {};

  // pick test subjects from the payload using the tool's own gate evaluator
  const subj = await page.evaluate(() => {
    const rows = window.DATA.rows;
    let disarmed = null, withBase = null, noAdtv = null;
    for (const r of rows) {
      if (!disarmed && r.setups && r.setups.length) {
        const g = evaluateStockGates(r);
        if (g.enabled && !g.passed) disarmed = r.s;
      }
      if (!withBase && r.baseHi && r.px && !r.etf) withBase = r.s;
      if (!noAdtv && (r.adtvCr === null || r.adtvCr === undefined)) noAdtv = r.s;
      if (disarmed && withBase && noAdtv) break;
    }
    return { disarmed, withBase, noAdtv };
  });
  out.subjects = subj;

  // C2: disarmed drawer withholds plan
  if (subj.disarmed) {
    await page.evaluate((s) => openDrawer(s), subj.disarmed);
    await page.waitForTimeout(800);
    out.c2 = await page.evaluate(() => {
      const note = document.getElementById("plan-withheld-note");
      const tp = document.getElementById("tradeplan");
      return { noteShown: note && note.style.display !== "none" && /withheld/.test(note.textContent),
               tpClass: tp ? tp.classList.contains("plan-withheld") : false,
               pivotVal: document.getElementById("tp-pivot").textContent };
    });
    await page.evaluate(() => closeDrawer());
  } else out.c2 = "no disarmed subject today";

  // C3: with-base drawer shows distance + ADR on the boxes
  if (subj.withBase) {
    await page.evaluate((s) => openDrawer(s), subj.withBase);
    await page.waitForTimeout(800);
    out.c3 = await page.evaluate(() => ({
      pivot: document.getElementById("tp-pivot").textContent,
      stop: document.getElementById("tp-stop").textContent,
      hasDist: /% away/.test(document.getElementById("tp-pivot").innerHTML),
      hasAdr: /ADR/.test(document.getElementById("tp-stop").innerHTML),
      sizeLine: document.getElementById("tp-size-hud").textContent.slice(0, 60),
    }));
    await page.evaluate(() => closeDrawer());
  }

  // D3/D5: null-ADTV chip label
  out.d5 = await page.evaluate((s) => {
    const r = window.DATA.rows.find((x) => x.s === s);
    return { noAdtvSubject: s, etfField: r ? r.etf : null };
  }, subj.noAdtv);

  // E6: chips keyboard-reachable
  await page.evaluate(() => { const b = document.getElementById("btn-mode-pro"); if (b) b.click(); });
  await page.waitForTimeout(2000);
  out.e6 = await page.evaluate(() => {
    const chips = [...document.querySelectorAll(".chip")];
    return { total: chips.length, tabbable: chips.filter((c) => c.tabIndex === 0 && c.getAttribute("role") === "button").length };
  });

  // E7: drawer aria
  out.e7 = await page.$eval("#drawer", (d) => ({ role: d.getAttribute("role"), modal: d.getAttribute("aria-modal"), labelledby: d.getAttribute("aria-labelledby") }));

  // B2/B3
  out.b2_hiddenCanvases = await page.evaluate(() => [...document.querySelectorAll("canvas")].filter((c) => c.style.display === "none" || c.offsetWidth === 0).length);
  out.b3 = await page.evaluate(() => window.SatMapsIndicators ? Object.keys(window.SatMapsIndicators) : null);

  // D9: banner present + hidden (healthy build), flag false
  out.d9 = await page.evaluate(() => ({
    flag: window.DATA.featuresDegraded,
    bannerHidden: document.getElementById("degraded-banner") ? document.getElementById("degraded-banner").hidden : null,
  }));

  // E15/E13/E9 static checks
  out.e15 = await page.evaluate(() => ({
    skipLink: !!document.querySelector(".skip-link"),
    srH2: document.querySelectorAll("h2.sr-only").length,
  }));
  out.e13 = await page.evaluate(() => [...document.styleSheets].some((ss) => { try { return [...ss.cssRules].some((r) => r.media && /prefers-reduced-motion/.test(r.media.mediaText)); } catch (e) { return false; } }));

  // F3: RRG draws with more label slots (no error) — switch view
  const rrgBtn = await page.$('.viewmodes button[data-view="rrg"]');
  if (rrgBtn) { try { await rrgBtn.click(); await page.waitForTimeout(1200); } catch (e) {} }
  out.f3_rrgRendered = await page.evaluate(() => {
    const c = document.getElementById("rrg");
    return c && c.width > 0;
  });

  console.log(JSON.stringify(out, null, 1));
  await browser.close();
  process.exit(0);
})();
