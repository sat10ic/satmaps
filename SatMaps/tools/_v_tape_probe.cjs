#!/usr/bin/env node
/* tools/_v_tape_probe.cjs — scratch (V lane): why is #band-tape not "visible" on
 * the landing? Prints its rect, computed display/visibility/opacity and the first
 * hidden ancestor. Not part of the Gate V package.
 *   node tools/_v_tape_probe.cjs < /dev/null
 */
"use strict";
const path = require("path");
const os = require("os");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

(async () => {
  const preview = path.join(os.tmpdir(), "satmaps_v_preview_main.html");
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto("file:///" + preview.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(2500);
  const out = await page.evaluate(() => {
    const t = document.getElementById("band-tape");
    if (!t) return { present: false };
    const r = t.getBoundingClientRect();
    const cs = getComputedStyle(t);
    let hiddenBy = null;
    let n = t;
    while (n && n.nodeType === 1) {
      const c = getComputedStyle(n);
      if (c.display === "none" || c.visibility === "hidden" || parseFloat(c.opacity) <= 0.01) {
        hiddenBy = { cls: String(n.className || n.tagName), display: c.display, visibility: c.visibility, opacity: c.opacity };
        break;
      }
      n = n.parentNode;
    }
    return {
      present: true,
      rect: { x: r.x, y: r.y, w: r.width, h: r.height, bottom: r.bottom },
      display: cs.display, visibility: cs.visibility, opacity: cs.opacity,
      hidden_ancestor: hiddenBy,
      mode: document.body.className,
      scrollY: window.scrollY
    };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(String(e && e.stack ? e.stack : e)); process.exit(2); });
