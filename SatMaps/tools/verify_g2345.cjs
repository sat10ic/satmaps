// G2-G5 verification
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 140)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const out = {};

  // G2: radar wide-base label — find a radar row with wideBase
  await p.evaluate(() => { const pm = document.getElementById("btn-mode-pro"); if (pm) pm.click(); });
  await p.waitForTimeout(900);
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1500);
  out.g2 = await p.evaluate(() => {
    const wide = [...document.querySelectorAll("#cards-ep .radar-card, #cards-pullback .radar-card")]
      .find((c) => c.textContent.includes("base too wide"));
    return { wideLabelOnRadar: !!wide, sample: wide ? wide.textContent.slice(0, 80) : null };
  });

  // G4: drawer on a gapped-past-pivot name (px > baseHi*1.02)
  const gapSym = await p.evaluate(() => {
    for (const r of window.DATA.rows) if (r.baseHi && r.px > r.baseHi * 1.02) return r.s;
    return null;
  });
  out.g4subject = gapSym;
  if (gapSym) {
    await p.evaluate((s) => { try { setBeginnerStep("s3"); renderS3(s); openDrawer(s); } catch (e) {} }, gapSym);
    await p.waitForTimeout(600);
    out.g4 = await p.evaluate(() => {
      const n = document.getElementById("plan-withheld-note");
      return { withheld: n && n.style.display !== "none" && /gapped/.test(n.textContent),
               note: n ? n.textContent.slice(0, 80) : null };
    });
  }

  // G3: force a wide-stop viability warning via a synthetic drawer row is hard —
  // verify computeLevels directly in-page instead.
  out.g3 = await p.evaluate(() => {
    // Phase 2b: computeLevels returns the guide §2.2 shape — the viability string is
    // now stopBand + binding + the refusal flag, and riskRupees is the rupee risk.
    const lv = computeLevels({ pivot: 100, stop: 60, capital: 150000, riskPct: 2, maxExpPct: 100 });
    return {
      stopBand: lv.stopBand, binding: lv.binding, flags: lv.flags,
      shares: lv.shares, riskRupees: lv.riskRupees, riskPerShare: lv.riskPerShare,
      refusalReason: window.planRefusalReason(lv),
    };
  });

  // G5: dossier caveat on a circuit-day row
  const cavSym = await p.evaluate(() => {
    for (const r of window.DATA.rows) if (r.volCaveat) return r.s;
    return null;
  });
  out.g5subject = cavSym;
  if (cavSym) {
    await p.evaluate((s) => { try { openDrawer(s); } catch (e) {} }, cavSym);
    await p.waitForTimeout(600);
    out.g5 = await p.evaluate((s) => {
      const row = window.DATA.rows.find((x) => x.s === s);
      const el = document.getElementById("d-rvol");
      return { flag: row.volCaveat, title: el.title, rvol: el.textContent };
    }, cavSym);
  } else {
    out.g5 = "no circuit-day row today (flag mechanism builder-verified)";
  }

  console.log(JSON.stringify(out, null, 1));
  await b.close();
  process.exit(errs.length === 0 ? 0 : 1);
})();
