// Reproduce: dead buttons in beginner CARDS view (owner report 2026-09-19)
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  p.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text().slice(0, 200)); });
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(3000);

  const state0 = await p.evaluate(() => ({ period: STATE.period, view: STATE.view, mode: STATE.mode }));

  // 1. window buttons (3D)
  const btn3d = await p.$("button[data-period='3'], #btn-3d, .winbtn[data-p='3']");
  let clicked3d = null;
  if (btn3d) { try { await btn3d.click(); clicked3d = "ok"; } catch (e) { clicked3d = "throw: " + String(e).slice(0, 80); } }
  await p.waitForTimeout(800);
  const state1 = await p.evaluate(() => ({ period: STATE.period }));

  // enumerate the window button row to know the real selectors
  const winBtns = await p.evaluate(() => {
    const cands = [...document.querySelectorAll("button, .btn")].filter((b) => /^(today|3D|5D|7D|14D|1M|3M|6M)$/.test((b.textContent || "").trim()));
    return cands.slice(0, 10).map((b) => ({ txt: b.textContent.trim(), id: b.id, cls: b.className.slice(0, 40), hasOnclick: !!b.getAttribute("onclick"), listeners: typeof b.onclick }));
  });

  // 2. breadth expander (details element)
  const brd = await p.$("#breadthpanel");
  let brdToggled = null;
  if (brd) {
    const before = brd.open;
    try { await p.$("#breadthpanel summary").then((s) => s.click()); } catch (e) {}
    await p.waitForTimeout(500);
    brdToggled = { before, after: await p.evaluate(() => document.getElementById("breadthpanel").open) };
  }

  // 3. tape more expander
  const more = await p.$("#tape-more");
  let moreToggled = null;
  if (more) {
    const before = await p.evaluate(() => document.getElementById("tape-more").open);
    try { await (await p.$("#tape-more summary")).click(); } catch (e) {}
    await p.waitForTimeout(400);
    moreToggled = { before, after: await p.evaluate(() => document.getElementById("tape-more").open) };
  }

  // 4. a LEADING industry pill
  const pill = await p.evaluate(() => {
    const el = document.querySelector(".leading-pill, [class*='leading']");
    return el ? { cls: el.className.slice(0, 60), tag: el.tagName, txt: (el.textContent || "").slice(0, 40) } : null;
  });

  console.log(JSON.stringify({ state0, clicked3d, state1, winBtns: winBtns.slice(0, 4), brdToggled, moreToggled, pill, errs: errs.slice(0, 10) }, null, 1));
  await b.close();
})();
