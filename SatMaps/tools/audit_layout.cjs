// tools/audit_layout.cjs - layout/visual audit of the boot screen + each route
"use strict";
const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: "dark" });
  const errs = [];
  page.on("pageerror", (e) => errs.push("pageerror: " + e.message));
  page.on("console", (m) => { if (m.type() === "error") errs.push("console: " + m.text()); });
  await page.goto("file:///" + path.join(SATMAPS, "design/prototype/rts_game.html").replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  const audit = await page.evaluate(() => {
    const out = { overflowX: document.documentElement.scrollWidth > window.innerWidth, issues: [], boxes: {} };
    const box = (sel) => {
      const el = document.querySelector(sel);
      if (!el) return { missing: true };
      const r = el.getBoundingClientRect();
      return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
    };
    // key boot-screen boxes
    [".cmdbar", ".cmdbar-top", "#mode-note", "#density-note", "#brief", "#brief-lines", "#brief-ack",
     ".stack-grid", "#ladder", "#roster", "#commandbar", "#scarcity", "#screen-nav", ".cmdbar-ctl"
    ].forEach((s) => { out.boxes[s] = box(s); });

    // overflow checks: any element wider than viewport or text clipped
    document.querySelectorAll("body *").forEach((el) => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && (r.right > window.innerWidth + 2 || r.left < -2)) {
        out.issues.push("h-overflow: " + (el.id || el.className || el.tagName) + " right=" + Math.round(r.right));
      }
      if (el.scrollHeight > el.clientHeight + 4 && getComputedStyle(el).overflow === "hidden" && el.clientHeight > 0) {
        out.issues.push("v-clip: " + (el.id || el.className || el.tagName) + " " + el.clientHeight + "<" + el.scrollHeight);
      }
    });
    // zero-height visible containers that should have content
    [".stack-grid", "#ladder", "#roster", "#brief-lines"].forEach((s) => {
      const el = document.querySelector(s);
      if (el && !el.closest("[hidden]") && el.getBoundingClientRect().height === 0) out.issues.push("zero-height: " + s);
    });
    // overlapping top-bar items
    const items = Array.from(document.querySelectorAll(".cmdbar-top > *")).map((el) => {
      const r = el.getBoundingClientRect();
      return { k: el.className || el.id, x: Math.round(r.x), w: Math.round(r.width), h: Math.round(r.height) };
    });
    out.cmdbarItems = items;
    // boot visible text summary
    out.bootText = document.querySelector("#screen-stack").innerText.replace(/\s+/g, " ").slice(0, 600);
    out.workflow = document.body.getAttribute("data-workflow");
    return out;
  });
  console.log(JSON.stringify({ errs, audit }, null, 1).slice(0, 3500));
  await page.screenshot({ path: path.join(SATMAPS, "views/audit_boot_1920.png") });
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
