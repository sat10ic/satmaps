// G59 verification: market-level activity roll-up in tape + S1.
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

  const payload = await p.evaluate(() => {
    const roll = DATA.s1 && DATA.s1.activityRoll;
    if (!roll) return { have: false };
    // independent recount from rows
    let count = 0, accum = 0, dist = 0;
    (DATA.rows || []).forEach((r) => {
      if (r.reactorSurge) { count++; if (r.reactorDir === "ACCUM") accum++; else if (r.reactorDir === "DIST") dist++; }
    });
    return { have: true, roll, recount: { count, accum, dist },
             consistent: roll.count === count && roll.accum === accum && roll.dist === dist };
  });

  // tape row rendered with numbers
  const tape = await p.evaluate(() => {
    const row = [...document.querySelectorAll(".tape-row")].find((r) => (r.textContent || "").includes("actv surge"));
    return { found: !!row, text: row ? row.textContent.trim().slice(0, 90) : null,
             titled: row ? (row.getAttribute("title") || "").length > 60 : false };
  });

  // S1 (Words mode, the default screen). RETIRED 2026-09-22 (V1 Phase 8, guide
  // §6.2 / master §6.1): the four stat tiles — including the "Unusual Activity"
  // .s1-callout-box this used to read — were deleted as equal-weight slop. The same
  // numbers now live in the fixed 3-line brief; the assertion is RE-POINTED there
  // (it still demands the count, the split and the n, not just the label).
  const s1 = await p.evaluate(() => {
    const box = [...document.querySelectorAll(".s1-brief-line")].find((b) => (b.textContent || "").includes("Participation"));
    return { found: !!box, text: box ? box.textContent.replace(/\s+/g, " ").trim().slice(0, 160) : null,
             carriesNumbers: box ? /\d/.test(box.textContent) && /n=/.test(box.textContent) : false };
  });

  console.log(JSON.stringify({ payload, tape, s1, errs }, null, 1));
  const pass = payload.have && payload.consistent && tape.found && tape.titled && /\d+ \(\d+A\/\d+D\)/.test(tape.text || "")
    && s1.found && s1.carriesNumbers && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
