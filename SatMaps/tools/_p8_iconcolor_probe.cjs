#!/usr/bin/env node
/* tools/_p8_iconcolor_probe.cjs — one-off Phase 8 probe (browser).
 *
 * Question it answers: do the inline SVG icons actually paint in the colour of the
 * text they sit beside, or did the build/helper strip the <svg> root's
 * stroke="currentColor" fill="none" (leaving SVG's default black fill on a dark UI)?
 *
 *   node tools/_p8_iconcolor_probe.cjs <html_path>   >  out.json      (no pipes)
 */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
function loadPlaywright() {
  const cands = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
  const tried = [];
  for (const c of cands) { try { return require(c); } catch (e) { tried.push(c); } }
  throw new Error("playwright not resolvable: " + tried.join(", "));
}
(async () => {
  const html = process.argv[2];
  if (!html) throw new Error("usage: node tools/_p8_iconcolor_probe.cjs <html_path>");
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 2 })).newPage();
  await page.goto("file:///" + path.resolve(html).split(path.sep).join("/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => typeof window.DATA !== "undefined", null, { timeout: 180000 });
  await page.waitForTimeout(2500);
  const res = await page.evaluate(() => {
    const out = [];
    const icons = Array.from(document.querySelectorAll("svg.ic")).filter((s) => s.getBoundingClientRect().width > 0);
    for (const s of icons.slice(0, 25)) {
      const el = s.querySelector("path, circle, rect, polyline, line, polygon") || s;
      const cs = getComputedStyle(el);
      const host = s.parentElement ? getComputedStyle(s.parentElement) : null;
      out.push({
        host_class: String(s.parentElement ? s.parentElement.className : "").split(" ")[0] || null,
        child: el.tagName,
        fill: cs.fill, stroke: cs.stroke, stroke_width: cs.strokeWidth,
        host_color: host ? host.color : null,
        invisible_black_fill: cs.fill === "rgb(0, 0, 0)" && cs.stroke === "none",
      });
    }
    const black = out.filter((o) => o.invisible_black_fill).length;
    return { svg_ic_total: document.querySelectorAll("svg.ic").length, visible_icons: icons.length, black_fill_children: black, sample: out.slice(0, 8) };
  });
  console.log(JSON.stringify(res, null, 1));
  await browser.close();
})();
