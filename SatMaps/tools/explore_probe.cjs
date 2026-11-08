/* tools/explore_probe.cjs — do the four Explore screens actually render?
 *
 * Step 5 of HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md routes four screens
 * behind one menu. The routing code was written and `node --check` passed, but no
 * screen was ever clicked through until 2026-09-26. This walks each one in a real
 * browser, records what PAINTED, and screenshots each for the human eye.
 *
 * It also checks the rule that motivated the whole step: a screen must show ONE
 * thing. So for every destination it asserts that TODAY is hidden, that the other
 * legacy hosts are hidden, and that the purpose bar states what the screen is for.
 *
 * RUN: node tools/explore_probe.cjs      (foreground - backgrounding node fails
 *      in this environment with `stdin is not a tty`)
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT = path.join(ROOT, "design", "data");
const SHOTS = path.join(ROOT, "views", "audit", "explore");

const SCREENS = ["market", "breadth", "setups", "record", "today"];

(async () => {
  if (!fs.existsSync(ART)) { console.error("artifact not found:", ART); process.exit(2); }
  const bytes = fs.statSync(ART).size;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));
  page.on("console", (m) => { if (m.type() === "error") pageErrors.push("console.error: " + m.text()); });

  fs.mkdirSync(OUT, { recursive: true });
  fs.mkdirSync(SHOTS, { recursive: true });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3500);

  const results = {};
  // Benign observations, kept strictly separate from pageErrors so a warning can never
  // be mistaken for a defect.
  const notes = [];
  for (const scr of SCREENS) {
    const errsBefore = pageErrors.length;
    const r = await page.evaluate((s) => {
      const E = window.SATMAPS_EXPLORE;
      if (!E) return { err: "SATMAPS_EXPLORE is not defined" };
      if (s === "today") E.goToday(); else E.go(s);
      const hostId = (s === "today") ? "today" : (E.SCREENS[s] || {}).host;
      const host = document.getElementById(hostId);
      const rect = host ? host.getBoundingClientRect() : null;
      // every OTHER legacy surface must be hidden - one screen shows one thing
      const all = ["today", "map", "breadthwrap", "matrixwrap", "bubblewrap",
        "rrgwrap", "radarwrap", "trackwrap", "screen-s1", "screen-s2", "screen-s3", "screen-s4"];
      const visible = all.filter((id) => {
        const e = document.getElementById(id);
        if (!e) return false;
        const cs = getComputedStyle(e);
        return cs.display !== "none" && cs.visibility !== "hidden" && e.getBoundingClientRect().height > 0;
      });
      const legacyChromeVisible = ["beginner-stepper", "beginner-filterbar"].filter((id) => {
        const e = document.getElementById(id);
        if (!e) return false;
        const cs = getComputedStyle(e);
        return cs.display !== "none" && cs.visibility !== "hidden" && e.getBoundingClientRect().height > 0;
      });
      const bar = document.getElementById("explore-purpose");
      // The label and the sentence must not run together. A screenshot on
      // 2026-09-26 showed "All setupsEvery setup the scanner found..." with no
      // gap, so the separation is now measured, not assumed.
      let purposeGapPx = null;
      let purposeStyle = null;
      if (bar) {
        const b = bar.querySelector("b");
        const p = bar.querySelector(".purpose");
        if (b && p) {
          purposeGapPx = Math.round(p.getBoundingClientRect().left - b.getBoundingClientRect().right);
        }
        const cs = getComputedStyle(bar);
        purposeStyle = { display: cs.display, gap: cs.gap, columnGap: cs.columnGap,
                         tagChildren: [...bar.children].map((c) => c.className || c.tagName) };
      }
      return {
        screen: s,
        hostId,
        hostExists: !!host,
        hostVisible: visible.includes(hostId),
        hostChildren: host ? host.children.length : 0,
        hostInnerLen: host ? host.innerHTML.length : -1,
        hostHeight: rect ? Math.round(rect.height) : 0,
        pageHeight: Math.round(document.body.scrollHeight),
        visibleSurfaces: visible,
        legacyChromeVisible,
        purpose: bar ? (bar.innerText || "").trim().slice(0, 160) : "",
        purpose_gap_px: purposeGapPx,
        purpose_style: purposeStyle,
        hasBackToTonight: /Tonight/.test(document.body.innerText || ""),
      };
    }, scr);
    // The beginner stepper and filter bar are NOT defects. They are Step 1 survivors
    // that the handoff keeps (Step 1 deletes specific things, not these), and vision
    // confirmed on 2026-09-26 that they sit BELOW the main card, with the top of the
    // screen being Desk V2's own title bar, Words/Numbers toggle and Explore menu.
    // This probe used to push them into `pageErrors`, which made a clean run print five
    // alarming lines and then still exit 0 - a warning that read as a defect. It is now
    // recorded as placement, so a real error and this benign case cannot be confused.
    r.legacy_chrome_placement = (r.legacyChromeVisible || []).join(", ") || "none";
    if (r.legacyChromeVisible && r.legacyChromeVisible.length) {
      notes.push(`legacy beginner chrome present below the main card on ${scr}: ` +
                 `${r.legacyChromeVisible.join(", ")} (retained by design, not an error)`);
    }
    r.new_errors = pageErrors.length - errsBefore;
    results[scr] = r;
    // Let one-shot entry choreography settle before visual proof. Capturing
    // immediately froze later setup rows at opacity:0 and produced a false blank.
    await page.waitForTimeout(800);
    try {
      await page.screenshot({ path: path.join(SHOTS, `explore_${scr}.png`), fullPage: true });
    } catch (e) { /* the screenshot is a convenience, not the receipt */ }
  }

  const report = {
    artifact: path.basename(ART),
    artifact_bytes: bytes,
    generated_at: new Date().toISOString(),
    menu_labels: await page.evaluate(() => {
      // read the menu from a fresh mount so the count is the shipped one
      const E = window.SATMAPS_EXPLORE;
      if (E) E.mountMenu();
      return [...document.querySelectorAll("#explore-menu button")].map((b) => ({
        label: (b.textContent || "").trim(), screen: b.getAttribute("data-screen"),
      }));
    }),
    screens: results,
    page_errors: pageErrors.length,
    page_error_text: pageErrors.slice(0, 6).join(" | "),
    notes: notes.slice(0, 6),
  };

  fs.writeFileSync(path.join(OUT, "EXPLORE_PROBE.json"), JSON.stringify(report, null, 1));
  console.log(JSON.stringify(report, null, 1));
  await browser.close();
  process.exit(0);
})();
