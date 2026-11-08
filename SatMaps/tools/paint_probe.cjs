/* tools/paint_probe.cjs — does TODAY actually PAINT?
 *
 * The acceptance gate (tools/desk_v2_gate.py) reads the artifact's source. On
 * 2026-09-26 it reported 60/60 PASS while #today had innerHTML.length === 0 on
 * every sample after a clean load: the screen was blank and the gate could not
 * see it. This probe is the missing half - it loads the artifact in Chromium and
 * writes what was ACTUALLY PAINTED to design/data/PAINT_PROBE.json, which the gate
 * then reads. A missing or stale report fails the gate; it is never a skip.
 *
 * RUN: node tools/paint_probe.cjs            (foreground - backgrounding node
 *      fails in this environment with `stdin is not a tty`)
 */
const fs = require("fs");
const path = require("path");
// Playwright is resolved by ABSOLUTE path, copied from tools/desk_audit.cjs:12.
// `NODE_PATH` does not work here (measured 2026-09-26: Cannot find module
// 'playwright'), because NODE_PATH is only consulted for non-relative requires
// after node walks the local node_modules chain, and this repo has no local copy.
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT = path.join(ROOT, "design", "data");

(async () => {
  if (!fs.existsSync(ART)) {
    console.error("artifact not found:", ART);
    process.exit(2);
  }
  const bytes = fs.statSync(ART).size;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });

  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String(e && e.message || e)));
  page.on("console", (m) => {
    if (m.type() === "error") pageErrors.push("console.error: " + m.text());
  });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  // sample repeatedly: a screen that paints late would show as a rising length
  const samples = [];
  for (let i = 0; i < 8; i++) {
    samples.push(await page.evaluate(() => {
      const t = document.getElementById("today");
      return t ? t.innerHTML.length : -1;
    }));
    await page.waitForTimeout(400);
  }
  await page.waitForTimeout(600);

  const dom = await page.evaluate(() => {
    const t = document.getElementById("today");
    const txt = (sel) => {
      const e = document.querySelector(sel);
      return e ? (e.innerText || e.textContent || "").trim() : "";
    };
    const r = t ? t.getBoundingClientRect() : null;
    return {
      today_len: t ? t.innerHTML.length : -1,
      today_height: r ? Math.round(r.height) : 0,
      today_elements: [...document.querySelectorAll("#today [data-el]")].map(
        (e) => e.getAttribute("data-el")),
      t1_cols: document.querySelectorAll("[data-el=T1] .today-t1-col").length,
      t1_text: txt("[data-el=T1]"),
      t2_text: txt("[data-el=T2]"),
      p_rows: document.querySelectorAll("#today .today-p-row").length,
      m_rows: document.querySelectorAll("#today .today-m-row").length,
      p0_text: txt("[data-el=P0]"),
      first_p_text: txt("#today .today-p-row"),
      explore_menu: !!document.getElementById("explore-menu"),
      // duplicated chrome is not an error, so it is counted explicitly (found by
      // looking at a screenshot on 2026-09-26: two adjacent Explore buttons)
      explore_buttons: [...document.querySelectorAll("#today button")]
        .filter((b) => /explore/i.test(b.textContent || "")).length,
      explore_menus: document.querySelectorAll("#explore-menu").length,
      page_height: Math.round(document.body.scrollHeight),
      mode: document.body.className,
    };
  });

  const report = Object.assign({
    artifact: path.basename(ART),
    artifact_bytes: bytes,
    generated_at: new Date().toISOString(),
    samples,
  }, dom, {
    page_errors: pageErrors.length,
    page_error_text: pageErrors.slice(0, 5).join(" | "),
  });

  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "PAINT_PROBE.json"), JSON.stringify(report, null, 1));

  // a screenshot for the human eye - the DOM probe proves structure, the image
  // proves it is not a mess
  try {
    await page.screenshot({ path: path.join(OUT, "..", "..", "views", "audit", "today", "today_paint.png"), fullPage: true });
  } catch (e) { /* the screenshot is a convenience, not the receipt */ }

  console.log(JSON.stringify(report, null, 1));
  await browser.close();
  process.exit(0);
})();
