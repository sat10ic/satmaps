/* S-11 DOM dump: pulse-strip grid geometry + pulse-data + chips + nav-more. Read-only. */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const argv = process.argv.slice(2);
const FILE = path.resolve(argv[0]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2500);
  const out = await page.evaluate(() => {
    const R = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
    const chain = (e) => { const a = []; let n = e; for (let i = 0; i < 4 && n; i++) { a.push(n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + "." + String(n.className || "").split(" ").slice(0, 2).join(".") + R(n)); n = n.parentElement; } return a; };
    const strip = document.getElementById("pulse-strip") || document.querySelector(".pulse-strip");
    const sd = strip ? getComputedStyle(strip) : null;
    const kids = strip ? [...strip.children].map((c) => ({ id: c.id, cls: String(c.className || ""), rect: R(c), gcs: getComputedStyle(c).gridColumnStart, gcs2: getComputedStyle(c).gridRowStart })) : [];
    const pd = document.getElementById("pulse-data");
    const pdd = pd ? getComputedStyle(pd) : null;
    const chips = [...document.querySelectorAll("button")].filter((x) => ["3D","5D","7D","14D","1M","3M","6M"].includes((x.textContent || "").trim()));
    const c0 = chips[0];
    const nm = document.getElementById("nav-more");
    const ch = document.querySelector(".nav-more-chevron");
    return {
      strip: strip ? { rect: R(strip), display: sd.display, gtc: sd.gridTemplateColumns, flow: sd.gridAutoFlow, overflowX: sd.overflowX, overflowY: sd.overflowY, h: sd.height, scrollH: strip.scrollHeight, clientH: strip.clientHeight, children: kids } : null,
      pulseData: pd ? { rect: R(pd), display: pdd.display, position: pdd.position, visibility: pdd.visibility, opacity: pdd.opacity, zIndex: pdd.zIndex, chain: chain(pd) } : null,
      chip0: c0 ? { txt: (c0.textContent || "").trim(), rect: R(c0), chain: chain(c0) } : null,
      navMore: nm ? { rect: R(nm), chain: chain(nm) } : null,
      chevron: ch ? { rect: R(ch), chain: chain(ch) } : null,
    };
  });
  console.log(JSON.stringify(out, null, 2));
  await b.close();
})();
