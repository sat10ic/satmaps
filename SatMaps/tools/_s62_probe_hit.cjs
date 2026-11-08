"use strict";
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const source = fs.readFileSync(path.join(root, "ui", "js", "lab.js"), "utf8");
const styles = ["app.css", "lab.css", "newsprint_needed.css"].map((n) => fs.readFileSync(path.join(root, "ui", "css", n), "utf8")).join("\n");
const EVENTS = JSON.parse(fs.readFileSync(path.join(root, "tools", "fixtures", "_s62_probe_event.json"), "utf8"));

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  page.on("pageerror", (e) => console.log("PAGEERROR", String(e)));
  await page.setContent("<main id=\"labwrap\"></main>");
  await page.addStyleTag({ content: styles });
  await page.evaluate((input) => { window.DATA = input; }, { lab: null, epBoard: { status: "ok", schemaVersion: "ep-board-v1.0", session: "2026-10-01", source: { rightsStatus: "unverified" }, policy: {}, excluded: [], counts: { events: 1, excluded: 0 }, events: EVENTS } });
  await page.addScriptTag({ content: source });
  await page.evaluate(() => window.SATMAPS_LAB.mount(document.getElementById("labwrap")));
  const probe = await page.locator(".lab-ep-event-card svg.ep-strip").evaluate((svg) => {
    const resp = svg.querySelector(".resp");
    const box = resp.getBoundingClientRect();
    const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    const hit = document.elementFromPoint(cx, cy);
    const stack = document.elementsFromPoint(cx, cy).slice(0, 6).map((el) => ({
      tag: el.tagName, cls: el.getAttribute ? String(el.getAttribute("class")) : null,
      text: el.textContent ? el.textContent.slice(0, 40) : null,
    }));
    const lbgRects = [...svg.querySelectorAll("rect.lbg")].map((r) => { const b = r.getBoundingClientRect(); return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) }; });
    return { center: { cx: Math.round(cx), cy: Math.round(cy) }, box: { x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) }, hit: { tag: hit && hit.tagName, cls: hit && String(hit.getAttribute("class")), text: hit && hit.textContent && hit.textContent.slice(0, 40) }, stack, lbgRects };
  });
  console.log(JSON.stringify(probe, null, 2));
  await browser.close();
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
