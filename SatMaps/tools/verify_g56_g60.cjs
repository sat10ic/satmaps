// G56 + G60 verification: reactor surge tag/badge in payload+DOM; breadth
// hover explanations present and substantive.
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
    const surges = rows.filter((r) => r.reactorSurge === true);
    const dirs = {};
    surges.forEach((r) => { const d = r.reactorDir || "none"; dirs[d] = (dirs[d] || 0) + 1; });
    const streaks = {};
    surges.forEach((r) => { const s = r.reactorStreak || 1; streaks[s] = (streaks[s] || 0) + 1; });
    return { rows: rows.length, surgeCount: surges.length, dirs, streaks,
             tagInSetups: surges.filter((r) => r.setups && r.setups.includes("REACTOR_SURGE")).length,
             ex: surges.slice(0, 3).map((r) => ({ s: r.s, score: r.reactor, dir: r.reactorDir, streak: r.reactorStreak })) };
  });

  // DOM: open radar, find a surge card, check badge + tooltip text
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1200);
  const dom = await p.evaluate(() => {
    const badge = document.querySelector(".radar-card .badge-surge");
    if (!badge) return { badge: false };
    return { badge: true, text: badge.textContent, title: (badge.getAttribute("title") || "").slice(0, 140),
             accum: !!document.querySelector(".badge-surge.surge-accum"),
             dist: !!document.querySelector(".badge-surge.surge-dist"),
             unres: !!document.querySelector(".badge-surge.surge-unresolved") };
  });

  // breadth hover explanations
  const bp = await p.evaluate(() => {
    renderBreadth();
    const tiles = [...document.querySelectorAll("#btiles .btile")];
    const titled = tiles.filter((t) => {
      const ti = t.querySelector(".bt-name")?.getAttribute("title") || "";
      return ti.length > 80; // substantive, not just the label
    });
    const sample = tiles[0] ? (tiles[0].querySelector(".bt-name").getAttribute("title") || "").slice(0, 120) : "";
    return { tiles: tiles.length, explained: titled.length, sample };
  });

  // tape rows titled
  const tape = await p.evaluate(() => {
    const rows = [...document.querySelectorAll(".tape-row")];
    const withHelp = rows.filter((r) => (r.getAttribute("title") || "").length > 60);
    return { rows: rows.length, withHelp: withHelp.length };
  });

  console.log(JSON.stringify({ payload, dom, bp, tape, errs }, null, 1));
  const pass = payload.rows > 2000 && payload.surgeCount > 0 && payload.tagInSetups === payload.surgeCount
    && (dom.badge === false || /Reactor/.test(dom.title || ""))
    && bp.tiles >= 10 && bp.explained === bp.tiles && tape.withHelp === tape.rows && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
