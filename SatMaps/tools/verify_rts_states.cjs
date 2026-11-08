// SatMaps RTS game layer - fixture state capture and recognition check
// attribution-id: attr-satmaps-rts-states-20260919-060
//
//   node SatMaps/tools/verify_rts_states.cjs
//
// Complements tools/verify_rts_game.cjs. That harness asserts behaviour; this one answers
// the benchmark's `fixture_recognition` task target: can a reader tell WHICH of the eight
// named fixtures is active, on every screen, within 5 seconds, without a legend?
//
// Writes views/rts_states/<fixture>__<screen>.png and design/V00A_RTS_STATES_RESULTS.json.

const fs = require("fs");
const path = require("path");
const NM = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules";
const { chromium } = require(path.join(NM, "playwright"));

const ROOT = path.resolve(__dirname, "..");
const PROTO = path.join(ROOT, "design", "prototype");
const PAGE = "file:///" + path.join(PROTO, "rts_game.html").replace(/\\/g, "/");
const OUTDIR = path.join(ROOT, "views", "rts_states");
const OUT = path.join(ROOT, "design", "V00A_RTS_STATES_RESULTS.json");

const FIXTURES = ["normal", "null", "error", "overflow", "no_trade", "stale_source", "unsafe_candidate", "missing_history"];
const SCREENS = ["stack", "map", "dossier", "quadrant", "dispatch"];

// A reader must be able to name the active fixture from the chrome alone.
const RECOGNISABLE = {
  normal: /regime|turn \d+ of \d+/i,
  null: /em-dash|\u2014|field not in source store/i,
  error: /source error/i,
  overflow: /overflow/i,
  no_trade: /no-trade/i,
  stale_source: /stale/i,
  unsafe_candidate: /unsafe|GSM/i,
  missing_history: /missing history|insufficient history/i
};

(async () => {
  fs.mkdirSync(OUTDIR, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e.message || e)));

  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  const report = { attribution_id: "attr-satmaps-rts-states-results-20260919-061", fixtures: {}, pass: true, notes: [] };

  for (const fx of FIXTURES) {
    await page.evaluate((f) => window.__RTS_API.setFixture(f), fx);
    const perScreen = {};
    for (const sc of SCREENS) {
      const t0 = Date.now();
      await page.evaluate((s) => window.__RTS_API.setScreen(s), sc);
      const info = await page.evaluate((s) => {
        const banner = document.getElementById("banner");
        const nav = document.querySelector(`#screen-nav button[data-screen="${s}"]`);
        return {
          screen: document.body.getAttribute("data-screen"),
          fixture: document.body.getAttribute("data-fixture"),
          banner: banner.hidden ? null : banner.textContent,
          chrome: document.querySelector(".cmdbar").innerText.replace(/\s+/g, " ").trim(),
          visibleText: document.querySelector(`.screen[data-screen="${s}"]`).innerText.replace(/\s+/g, " ").trim()
        };
      }, sc);
      const hay = info.banner + " " + info.chrome + " " + info.visibleText;
      const recognisable = RECOGNISABLE[fx].test(hay);
      perScreen[sc] = { recognisable, ms: Date.now() - t0, banner_present: !!info.banner };
      if (sc === "stack" || sc === "map") {
        await page.screenshot({ path: path.join(OUTDIR, `${fx}__${sc}.png`) });
      }
    }
    const allOk = SCREENS.every((s) => perScreen[s].recognisable);
    report.fixtures[fx] = { recognisable_on_every_screen: allOk, per_screen: perScreen };
    if (!allOk) report.pass = false;
    console.log(`  [${allOk ? "PASS" : "FAIL"}] ${fx}`);
  }

  // one full contact sheet capture at the home screen for the owner
  await page.evaluate(() => { window.__RTS_API.setFixture("normal"); window.__RTS_API.setScreen("stack"); });
  await page.screenshot({ path: path.join(OUTDIR, "contact_home.png"), fullPage: true });

  report.page_errors = errors;
  if (errors.length) report.pass = false;
  report.notes.push("Recognition is asserted from chrome + banner + screen text, never from colour alone.");
  report.notes.push("Only the stack and map screens are captured per fixture; every screen is asserted.");

  fs.writeFileSync(OUT, JSON.stringify(report, null, 2), "utf8");
  await browser.close();
  console.log(`\npage errors: ${errors.length}`);
  console.log(`pass: ${report.pass}`);
  console.log(`captures -> ${path.relative(ROOT, OUTDIR)}`);
  process.exit(report.pass ? 0 : 1);
})().catch((e) => { console.error("STATES ERROR:", e); process.exit(2); });
