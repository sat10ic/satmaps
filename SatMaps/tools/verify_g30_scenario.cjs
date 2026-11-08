// G30 verification: scenario cursor — pointer over the drawer chart shows
// rupee loss-at-stop for a hypothetical entry, using the row's own plan stop.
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
  await p.waitForTimeout(1000);

  // open the first available radar card's drawer (radar has cards in pro mode)
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1200);
  const card = await p.$(".radar-card");
  if (card) { try { await card.click(); } catch (e) {} }
  await p.waitForTimeout(2000);

  const r = await p.evaluate(() => {
    const container = document.getElementById("lux-chart-container");
    const out = document.getElementById("d-scenario");
    if (!container || !out) return { have: false };
    if (typeof wireScenarioCursor !== "function") return { have: false, fn: false };
    const rect = container.getBoundingClientRect();
    if (rect.height <= 0) return { have: false, noRect: true };
    // synth pointermove at 40% height (entry above last price)
    const ev = new PointerEvent("pointermove", {
      bubbles: true, clientX: rect.left + rect.width / 2,
      clientY: rect.top + rect.height * 0.4,
    });
    container.dispatchEvent(ev);
    const fired = !out.hidden;
    const txt = out.textContent || "";
    const html = out.innerHTML || "";
    // a second dispatch with a chosen symbol row sanity: selected symbol has a plan?
    const rrow = (typeof allActiveRows === "function")
      ? allActiveRows().find((x) => x.s === STATE.selectedSymbol) : null;
    const hasPlan = !!(rrow && rrow.baseHi && rrow.baseLo && !rrow.wideBase);
    return { have: true, fired, txt: txt.slice(0, 120), html: html.slice(0, 160), hasPlan,
             sym: rrow ? rrow.s : null, stop: rrow ? rrow.baseLo : null };
  });

  console.log(JSON.stringify({ r, errs }, null, 1));
  const pass = r.have && r.fired && errs.length === 0 && (r.hasPlan ? /lose/i.test(r.html) : /No plan stop|no long size/i.test(r.txt));
  await b.close();
  process.exit(pass ? 0 : 1);
})();
