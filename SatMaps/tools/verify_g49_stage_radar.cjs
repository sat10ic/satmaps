// G49 verification: stage-grouped radar — badges equal stage tallies over the
// SAME filtered shortlist renderRadar groups; played column hidden by default.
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

  await p.evaluate(() => {
    const cb = document.getElementById("cb-group-stage");
    cb.checked = true;
    cb.onchange();
  });
  await p.waitForTimeout(1500);

  const r = await p.evaluate(() => {
    // replicate renderRadar's exact shortlist chain
    let rows = (DATA.rows || []).filter((x) => x.setups && x.setups.length > 0 && (x.ladder || 0) < 2 && !x.wideBase);
    if (STATE.hideFreshListings) rows = rows.filter((x) => (x.hist || 0) >= 21);
    if (STATE.minPrice > 0) rows = rows.filter((x) => (x.px || 0) >= STATE.minPrice);
    if (STATE.safeExecOnly) {
      rows = rows.filter((x) => {
        if (x.hazards && (x.hazards.includes("T2T") || x.hazards.includes("CIRCUIT_2PCT"))) return false;
        if (x.adtvCr !== null && x.adtvCr < 1.0) return false;
        const g = evaluateStockGates(x);
        if (g.enabled && !g.passed) return false;
        return true;
      });
    }
    if (STATE.hideCarriedOver) rows = rows.filter((x) => x.isNew);
    const tallies = { breaking: 0, running: 0, forming: 0, played: 0, none: 0 };
    rows.forEach((x) => {
      const st = primaryStage(x);
      if (st && tallies[st] !== undefined) tallies[st] += 1; else tallies.none += 1;
    });
    const badges = {
      breaking: parseInt(document.getElementById("badge-ep").textContent, 10),
      running: parseInt(document.getElementById("badge-ipo").textContent, 10),
      forming: parseInt(document.getElementById("badge-pullback").textContent, 10),
      played: parseInt(document.getElementById("badge-squeeze").textContent, 10),
    };
    const cardCounts = {
      breaking: document.querySelectorAll("#cards-ep .radar-card").length,
      running: document.querySelectorAll("#cards-ipo .radar-card").length,
      forming: document.querySelectorAll("#cards-pullback .radar-card").length,
    };
    return {
      tallies, badges, cardCounts,
      titles: {
        ep: document.getElementById("title-ep").textContent,
        squeeze: document.getElementById("title-squeeze").textContent,
      },
      playedColHidden: document.getElementById("col-squeeze").style.display === "none",
      noBaseNote: document.getElementById("stage-nobase-note").textContent,
      shortlist: rows.length,
    };
  });

  await p.evaluate(() => {
    const cb = document.getElementById("cb-show-played");
    cb.checked = true;
    cb.onchange();
  });
  await p.waitForTimeout(1200);
  const playedShown = await p.evaluate(() => ({
    hidden: document.getElementById("col-squeeze").style.display === "none",
    cards: document.querySelectorAll("#cards-squeeze .radar-card").length,
  }));

  // family mode restores titles
  await p.evaluate(() => {
    const cb = document.getElementById("cb-group-stage");
    cb.checked = false;
    cb.onchange();
  });
  await p.waitForTimeout(1000);
  const restored = await p.evaluate(() => document.getElementById("title-ep").textContent);

  console.log(JSON.stringify({ r, playedShown, restored, errs }, null, 1));
  const countsMatch = r.badges.breaking === r.tallies.breaking && r.badges.running === r.tallies.running
    && r.badges.forming === r.tallies.forming && r.badges.played === r.tallies.played;
  const cardsCapped = r.cardCounts.breaking <= 8 && r.cardCounts.running <= 8 && r.cardCounts.forming <= 8;
  const pass = countsMatch && cardsCapped && r.playedColHidden && playedShown.hidden === false
    && playedShown.cards === r.badges.played && r.titles.ep.includes("Breakouts Today")
    && restored.includes("Earnings") && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
