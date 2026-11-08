// G48 verification: lifecycle stage chips on radar cards + live criterion migration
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
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1500);

  const grab = () => p.evaluate(() => {
    const cards = [...document.querySelectorAll(".radar-card")];
    const chips = [];
    cards.forEach((c) => c.querySelectorAll(".stage-chip").forEach((el) =>
      chips.push({ cls: el.className.replace("stage-chip ", ""), txt: el.textContent.trim().slice(0, 40) })));
    const byCls = {};
    chips.forEach((ch) => { byCls[ch.cls] = (byCls[ch.cls] || 0) + 1; });
    return { cards: cards.length, chipCount: chips.length, byCls, sample: chips.slice(0, 8) };
  });

  const before = await grab();

  // live migration: switch to r1 (never fires) -> played chips must become running
  await p.evaluate(() => {
    const sel = document.getElementById("lc-criterion");
    sel.value = "r1";
    window.updateLifecycleFromUI();
  });
  await p.waitForTimeout(1200);
  const afterR1 = await grab();

  // back to default
  await p.evaluate(() => {
    const sel = document.getElementById("lc-criterion");
    sel.value = "ema10";
    window.updateLifecycleFromUI();
  });
  await p.waitForTimeout(1200);

  // settings card exists with the select wired
  const settings = await p.evaluate(() => {
    openSettingsModal();
    const sel = document.getElementById("lc-criterion");
    const n = document.getElementById("lc-nsess-n");
    return { hasSelect: !!sel, selValue: sel ? sel.value : null, hasN: !!n, nVal: n ? n.value : null };
  });

  console.log(JSON.stringify({ before, afterR1, settings, errs }, null, 1));
  const pass = before.chipCount >= 5 && before.byCls["st-forming"] > 0 && errs.length === 0
    && afterR1.byCls["st-played"] === undefined && settings.hasSelect && settings.hasN;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
