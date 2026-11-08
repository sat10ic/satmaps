/* tools/journal_probe.cjs — does the trade journal actually work?
 *
 * Step 6 built ui/js/journal.js, and tools/desk_v2_gate.py asserts its RULES by
 * reading the source. It never ran it. This executes it in the page: log a
 * position, confirm it shows, confirm it survives a reload, close it with a real
 * price, confirm a P/L appears ONLY then, and confirm the open row never shows
 * one - the rule that matters, since an invented open P/L is a fabricated number
 * about real money.
 *
 * RUN: node tools/journal_probe.cjs    (foreground only)
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT = path.join(ROOT, "design", "data");

(async () => {
  if (!fs.existsSync(ART)) { console.error("artifact not found:", ART); process.exit(2); }
  const bytes = fs.statSync(ART).size;
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String((e && e.message) || e)));

  const url = "file:///" + ART.replace(/\\/g, "/");
  await page.goto(url, { waitUntil: "load" });
  await page.waitForTimeout(3000);

  const r = { artifact: path.basename(ART), artifact_bytes: bytes, generated_at: new Date().toISOString() };

  // start from a clean journal so the result does not depend on prior runs
  await page.evaluate(() => { try { localStorage.removeItem("satmaps_journal_v1"); } catch (e) {} });
  await page.reload({ waitUntil: "load" });
  await page.waitForTimeout(3000);

  r.empty_state = await page.evaluate(() => {
    const t = document.getElementById("today");
    return {
      m_count: (document.querySelector("[data-el=M0]") || {}).innerText || "",
      m_rows: document.querySelectorAll("#today .today-m-row").length,
      empty_shown: /no positions|no open positions/i.test(t ? t.innerText : ""),
    };
  });

  // log a real position from the first plan row's levels
  r.logged = await page.evaluate(() => {
    const J = window.SATMAPS_JOURNAL;
    if (!J) return { err: "SATMAPS_JOURNAL missing" };
    const res = J.logPosition("AAVAS", 227.88, 232.65, 10, "probe entry");
    const dup = J.logPosition("AAVAS", 227.88, 232.65, 10, "second try");
    return { ok: res.ok, why: res.why, duplicate_rejected: !dup.ok, dup_why: dup.why,
             open_count: J.openPositions().length };
  });

  await page.evaluate(() => window.renderToday(document.getElementById("today")));
  await page.waitForTimeout(800);
  r.after_log = await page.evaluate(() => {
    const t = document.getElementById("today");
    const txt = t ? t.innerText : "";
    const rows = [...document.querySelectorAll("#today .today-m-row")].map((e) => (e.innerText || "").trim());
    return {
      m_rows: rows.length,
      rows,
      // the rule: an OPEN position must not show a rupee P/L
      open_row_shows_pl: /₹[\d,]*\s*[-+]\s*₹|profit|loss|P\/L/i.test(rows.join(" | ")),
      m_count: (document.querySelector("[data-el=M0]") || {}).innerText || "",
      persisted_key: !!localStorage.getItem("satmaps_journal_v1"),
    };
  });

  // survive a reload
  await page.reload({ waitUntil: "load" });
  await page.waitForTimeout(3000);
  r.after_reload = await page.evaluate(() => {
    const rows = [...document.querySelectorAll("#today .today-m-row")].map((e) => (e.innerText || "").trim());
    return { m_rows: rows.length, rows, survived: rows.length >= 1,
             m_count: (document.querySelector("[data-el=M0]") || {}).innerText || "" };
  });

  // closing without a real price must be refused
  r.close_without_price = await page.evaluate(() => {
    const J = window.SATMAPS_JOURNAL;
    const a = J.closePosition("AAVAS", null);
    const b = J.closePosition("NOSUCH", 100);
    return { null_refused: !a.ok, null_why: a.why, unknown_refused: !b.ok, unknown_why: b.why };
  });

  // A position with a stop ABOVE its entry: the old formula reported a real profit
  // as a negative R. No R may be published, and the reason must appear instead.
  await page.evaluate(() => window.SATMAPS_JOURNAL.logPosition("INVERTED", 227.88, 232.65, 10, "stop above entry"));
  const inv = await page.evaluate(() => window.SATMAPS_JOURNAL.closePosition("INVERTED", 240.00));
  r.inverted_stop = { ok: inv.ok, pl: inv.pl, rMult: inv.rMult, rWhy: inv.rWhy,
                      publishes_no_r: inv.rMult === null, reason_given: !!inv.rWhy };

  // A NORMAL long: stop below entry, so the R is meaningful and must be positive
  // for a gain. Entry 227.88, stop 220.00 (risk 7.88), exit 240.00 -> +1.54R.
  await page.evaluate(() => window.SATMAPS_JOURNAL.logPosition("LONGTEST", 227.88, 220.00, 10, "normal long"));
  const lng = await page.evaluate(() => window.SATMAPS_JOURNAL.closePosition("LONGTEST", 240.00));
  const expectR = (240.00 - 227.88) / (227.88 - 220.00);
  r.normal_long = { ok: lng.ok, pl: lng.pl, rMult: lng.rMult, rWhy: lng.rWhy,
                    expectR: Math.round(expectR * 1000) / 1000,
                    matches: Math.abs(lng.rMult - expectR) < 0.001,
                    sign_correct: lng.rMult > 0 };

  // now close it for real
  r.closed = await page.evaluate(() => {
    const J = window.SATMAPS_JOURNAL;
    const res = J.closePosition("AAVAS", 240.00);
    return { ok: res.ok, pl: res.pl, rMult: res.rMult, open_now: J.openPositions().length,
             closed_len: J.load().closed.length };
  });

  await page.evaluate(() => window.renderToday(document.getElementById("today")));
  await page.waitForTimeout(800);
  r.after_close = await page.evaluate(() => {
    const t = document.getElementById("today");
    const closed = [...document.querySelectorAll("#today .today-m-row.closed")].map((e) => (e.innerText || "").trim());
    return { closed_rows: closed.length, closed, m_count: (document.querySelector("[data-el=M0]") || "").innerText || "",
             shows_pl: /₹/.test(closed.join(" ")) };
  });

  // clean up so a later run starts from empty
  await page.evaluate(() => { try { localStorage.removeItem("satmaps_journal_v1"); } catch (e) {} });
  r.page_errors = pageErrors.length;
  r.page_error_text = pageErrors.slice(0, 5).join(" | ");

  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "JOURNAL_PROBE.json"), JSON.stringify(r, null, 1));
  console.log(JSON.stringify(r, null, 1));
  await browser.close();
  process.exit(0);
})();
