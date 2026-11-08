// tools/capture_desk_v2.cjs — the ORCHESTRATOR'S design-review capture matrix (owned by review, not by feature agents).
// Attribution-ID: attr-satmaps-desk-v2-design-review-20260921-216
//
//   node tools/capture_desk_v2.cjs <node-id>            e.g. node tools/capture_desk_v2.cjs EOD_THEME_HERO
//
// Captures, into design/desk_v2/reviews/<node-id>/ : desktop 1440x900, mid 1024x768, narrow 420x900,
// a 200% zoom pass (CSS zoom on the narrow width — the reflow probe), a reduced-motion pass, and a
// keyboard-focus pass (Tab x N). Full-page variants for length review. Nothing here asserts; the
// orchestrator grades the images. Run plain: `node tools/capture_desk_v2.cjs <node> < /dev/null`.
const path = require("path");
const fs = require("fs");
const NM = path.resolve(__dirname, "..", "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const ROOT = path.resolve(__dirname, "..");
const PAGE = "file:///" + path.join(ROOT, "design", "desk_v2", "desk_v2.html").replace(/\\/g, "/");

(async () => {
  const node = process.argv[2] || "unversioned";
  const outDir = path.join(ROOT, "design", "desk_v2", "reviews", node);
  fs.mkdirSync(outDir, { recursive: true });
  if (!fs.existsSync(path.join(ROOT, "design", "desk_v2", "desk_v2.html"))) {
    console.error("no design/desk_v2/desk_v2.html yet — build first:", "node tools/build_desk_v2.cjs");
    process.exit(2);
  }
  const shots = [];
  const browser = await chromium.launch();

  async function shoot(tag, vp, opts = {}) {
    const ctx = await browser.newContext({
      viewport: vp,
      reducedMotion: opts.reduce ? "reduce" : "no-preference",
      deviceScaleFactor: opts.dsf || 1,
    });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e).slice(0, 120)));
    await page.goto(PAGE, { waitUntil: "load" });
    await page.waitForTimeout(400);
    if (opts.zoom) await page.evaluate((z) => { document.documentElement.style.zoom = z; }, opts.zoom);
    if (opts.tabs) {
      for (let i = 0; i < opts.tabs; i++) { await page.keyboard.press("Tab"); await page.waitForTimeout(60); }
    }
    const file = path.join(outDir, tag + ".png");
    await page.screenshot({ path: file, fullPage: !!opts.full });
    shots.push({ tag, file, pageErrors: errors.length });
    await ctx.close();
  }

  await shoot("01_desktop_1440", { width: 1440, height: 900 }, { full: false });
  await shoot("02_desktop_1440_full", { width: 1440, height: 900 }, { full: true });
  await shoot("03_mid_1024", { width: 1024, height: 768 });
  await shoot("04_narrow_420", { width: 420, height: 900 });
  await shoot("05_narrow_420_full", { width: 420, height: 900 }, { full: true });
  await shoot("06_zoom200_1000", { width: 1000, height: 780 }, { zoom: 2 });
  await shoot("07_reduced_motion", { width: 1440, height: 900 }, { reduce: true });
  await shoot("08_keyboard_focus_12", { width: 1440, height: 900 }, { tabs: 12 });

  await browser.close();
  console.log(JSON.stringify({ node, outDir, shots }, null, 1));
})();
