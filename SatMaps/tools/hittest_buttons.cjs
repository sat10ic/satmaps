// Hit-test: what element actually sits on the 3D button's center?
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(3000);

  const info = await p.evaluate(() => {
    const btns = [...document.querySelectorAll("button")].filter((x) => (x.textContent || "").trim() === "3D");
    const out = [];
    btns.forEach((btn) => {
      const r = btn.getBoundingClientRect();
      const cs = getComputedStyle(btn);
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const hit = document.elementFromPoint(cx, cy);
      // walk up from btn to see if it's attached to the visible document
      let anc = [], n = btn;
      while (n && n !== document.body && anc.length < 8) {
        const c = getComputedStyle(n);
        anc.push(`${n.tagName}.${String(n.className).slice(0, 30)} disp=${c.display} vis=${c.visibility} pe=${c.pointerEvents} op=${c.opacity}`);
        n = n.parentElement;
      }
      out.push({ rect: { x: r.x, y: r.y, w: r.width, h: r.height }, disp: cs.display, vis: cs.visibility, pe: cs.pointerEvents,
                 hitIsSelf: hit === btn, hit: hit ? `${hit.tagName}.${String(hit.className).slice(0, 40)}` : null,
                 hitChain: (() => { let h = [], x = hit; while (x && h.length < 5) { h.push(`${x.tagName}.${String(x.className).slice(0, 30)}`); x = x.parentElement; } return h; })(),
                 ancestors: anc });
    });
    // same for the breadth summary
    const sum = document.querySelector("#breadthpanel summary");
    const sr = sum ? sum.getBoundingClientRect() : null;
    const sh = sum ? getComputedStyle(sum) : null;
    const bp = document.getElementById("breadthpanel");
    const bpc = bp ? getComputedStyle(bp) : null;
    return { btns: out, breadth: sum ? { rect: { w: sr.width, h: sr.height, y: sr.y }, disp: sh.display, panelDisp: bpc.display, panelOpen: bp.open, panelHidden: bp.hidden } : null,
             viewWrapDisplays: ["mapwrap", "cardsmapwrap", "radarwrap", "matrixwrap"].map((id) => {
               const el = document.getElementById(id);
               return el ? `${id}:${getComputedStyle(el).display}` : `${id}:missing`;
             }) };
  });
  console.log(JSON.stringify(info, null, 1));
  await b.close();
})();
