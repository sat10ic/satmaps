"use strict";
/* S-64 cold desktop review of the ACTUAL staged artifact, paired with the reference
 * artboards design/previews/newsprint_live_llm.html (24b Watchlist, 24c live masthead
 * FEED + Health / outbox).
 *
 * Passes:
 *   1. no-store pass (REAL clock): the FEED cell off state (monitor status only) and its
 *      Health link; the Watchlist off state; the Health live-inputs off state; no global
 *      LIVE label; readability floor; no horizontal overflow;
 *   2. fixture passes (labeled; store injected + fixed clock): the watchlist fixture
 *      (22 rows, designed states, rank-ordered sort, pause/resume, overflow notes with
 *      held-position protection, keyboard focus, 1600/1280), the feed cell active state,
 *      the health fixture (capabilities / rate limits / clocks / gaps / redacted outbox)
 *      and the health error state;
 *   3. paired reference captures of the 24b/24c artboards at the same viewports.
 * Report + shots -> views/audit/s64/. No remote requests; no page writes.
 *
 * Usage: node tools/s64_cold_review.cjs <artifact.html> [fixtures.json]
 * Attribution-ID: attr-satmaps-s64-watchlist-feed-health-20261005-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s64");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s64_watchlist_feed_health_20261005_hermes_sub01.html");
const fixturesPath = process.argv[3] || path.join(REPO, "tools", "live_shortlist", "fixtures", "s64_fixture_docs.json");
const reference = path.join(REPO, "design", "previews", "newsprint_live_llm.html");
const FIX = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const byId = {};
FIX.scenarios.forEach((s) => { byId[s.id] = s; });
const WATCH = byId["watchlist"];
const HEALTH = byId["health"];
const HEALTH_ERR = byId["health-error"];
const EX = WATCH.expect;
const report = { artifact: path.basename(artifact), fixtures: path.basename(fixturesPath),
  checks: [], failures: [], shots: [], consoleErrors: [], pageErrors: [], remoteRequests: [],
  readability: null, rowStates: null, overflow: null };
const check = (name, ok, detail) => {
  report.checks.push({ name, ok, detail: detail === undefined ? null : detail });
  if (!ok) report.failures.push(name + (detail ? " :: " + detail : ""));
  process.stdout.write((ok ? "PASS " : "FAIL ") + name + (ok || !detail ? "" : " :: " + detail) + "\n");
};
const rankOfCls = (cls) => (cls.indexOf("is-paused") >= 0 ? 3 : cls.indexOf("is-stale") >= 0 ? 1 :
  cls.indexOf("is-gap") >= 0 ? 2 : cls.indexOf("is-fresh") >= 0 ? 0 : 4);

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const shot = async (page, name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };
  const wire = (page, tag) => {
    page.setDefaultTimeout(120000);
    page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(`[${tag}] ` + m.text().slice(0, 200)); });
    page.on("pageerror", (e) => report.pageErrors.push(`[${tag}] ` + String(e).slice(0, 200)));
    page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
  };
  const loadArtifact = async (width, height, inject) => {
    const ctx = await browser.newContext({ viewport: { width, height } });
    if (inject) await ctx.addInitScript(inject.fn, inject.arg);
    const page = await ctx.newPage();
    wire(page, width + (inject ? "/fx" : ""));
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
    return { ctx, page };
  };
  const goWatchlist = async (page) => {
    await page.evaluate(() => { window.SATMAPS_EXPLORE.go("watchlist"); });
    await page.locator("#watchlistwrap .wl").waitFor({ state: "visible", timeout: 60000 });
    await page.waitForTimeout(250);
  };
  const goHealth = async (page) => {
    await page.evaluate(() => { window.SATMAPS_EXPLORE.go("health"); });
    await page.locator("#fh-health-live").waitFor({ state: "visible", timeout: 60000 });
    await page.waitForTimeout(250);
  };
  const textOf = (page, sel) => page.locator(sel).evaluate((n) => n.textContent);
  const rowsNow = (page) => page.evaluate(() => Array.from(document.querySelectorAll("#watchlistwrap .wl-row"))
    .map((r) => ({ sym: r.getAttribute("data-wl-sym"), cls: r.className, state: r.getAttribute("data-wl-state") })));
  const injectOf = (sc) => ({ fn: (arg) => { window.LIVE_SHORTLIST = arg.doc; const fixed = arg.now; Date.now = () => fixed; }, arg: { doc: sc.doc, now: Date.parse(sc.now_iso) } });

  try {
    /* ═══ pass 1 · no store (REAL clock) ═══════════════════════════════════════ */
    const p1 = await loadArtifact(1600, 1000);
    const page = p1.page;
    const feed = await page.locator("#feed-cell").evaluate((n) => ({
      state: n.getAttribute("data-feed-state"), text: n.textContent, hidden: n.hidden,
      btnTitle: n.querySelector("button") ? n.querySelector("button").title : null,
    }));
    check("no store: the FEED cell shows monitor status only (OFF · monitor off) and states it is not a freshness claim",
      feed.state === "off" && feed.hidden === false && /Feed/.test(feed.text) && /OFF/.test(feed.text) &&
      /monitor off/.test(feed.text) && /not a global freshness claim/.test(String(feed.btnTitle)),
      JSON.stringify(feed));
    await page.locator("#feed-cell").screenshot({ path: path.join(OUT, "s64_product_feedcell_off_1600.png") });
    report.shots.push("s64_product_feedcell_off_1600.png");

    await page.locator("#feed-cell button").click();
    await page.locator("#fh-health-live").waitFor({ state: "visible", timeout: 30000 });
    const hOff = await page.locator("#fh-health-live").evaluate((n) => ({ state: n.getAttribute("data-health-state"), text: n.textContent }));
    check("no store: the FEED cell links to Health and the Live inputs section renders its complete off state",
      hOff.state === "disabled" && /Live inputs/.test(hOff.text) && /OFF/.test(hOff.text) &&
      /No source is admitted; the monitor and delivery ship off by default/.test(hOff.text) &&
      /NOT EVALUATED/.test(hOff.text) && /Assistant · off by default/.test(hOff.text) &&
      /nothing here enables them\./.test(hOff.text), JSON.stringify({ state: hOff.state }));
    await page.locator("#fh-health-live").scrollIntoViewIfNeeded();
    await page.waitForTimeout(200);
    await shot(page, "s64_product_health_off_1600.png");

    await goWatchlist(page);
    const wOff = await page.evaluate(() => ({
      state: document.getElementById("watchlistwrap").getAttribute("data-watchlist-state"),
      text: document.getElementById("watchlistwrap").textContent,
      rows: document.querySelectorAll("#watchlistwrap .wl-row").length,
    }));
    check("no store: the Watchlist renders the calm off state with the named unlock (no rows invented)",
      wOff.state === "disabled" && wOff.rows === 0 && /Watchlist/.test(wOff.text) && /OFF/.test(wOff.text) &&
      /Admitted provider session/.test(wOff.text) && /needs: an admitted licensed source/.test(wOff.text) &&
      /NOT EVALUATED/.test(wOff.text) && /complete without the monitor/.test(wOff.text), JSON.stringify({ state: wOff.state, rows: wOff.rows }));
    await page.locator("#watchlistwrap .wl").scrollIntoViewIfNeeded();
    await page.waitForTimeout(200);
    await shot(page, "s64_product_watchlist_off_1600.png");

    const liveScan = await page.evaluate(() => {
      const scope = [document.querySelector("header.map-header"), document.getElementById("watchlistwrap"), document.getElementById("datahealthwrap")]
        .map((n) => (n ? n.textContent : "")).join(" ");
      return { hits: (scope.match(/\bLIVE\b/g) || []).length };
    });
    check("no global LIVE label anywhere on the masthead / Watchlist / Health surfaces", liveScan.hits === 0, JSON.stringify(liveScan));

    const readOff = await page.locator("#watchlistwrap").evaluate((node) => {
      const tiers = [];
      node.querySelectorAll("*").forEach((el) => {
        if (el.children.length === 0 && el.textContent && el.textContent.trim() && !el.closest("svg")) {
          tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize) });
        }
      });
      return { min: Math.min(...tiers.map((t) => t.size)), smallest: tiers.filter((t) => t.size < 9.5).slice(0, 4) };
    });
    check("readability: every visible Watchlist text tier >= 9.5px (off state)", readOff.min >= 9.5, JSON.stringify(readOff));

    const fitOff = await page.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      hostOverflow: (() => { const f = document.getElementById("watchlistwrap"); return f.scrollWidth <= f.clientWidth + 1; })(),
    }));
    check("1600: the Watchlist off state does not overflow horizontally", fitOff.docOverflow && fitOff.hostOverflow, JSON.stringify(fitOff));
    await p1.ctx.close();

    /* ═══ pass 2a · watchlist fixture (store injected + fixed clock, labeled) ══ */
    const p2 = await loadArtifact(1600, 1000, injectOf(WATCH));
    const pg = p2.page;
    await goWatchlist(pg);
    const head = await textOf(pg, "#watchlistwrap");
    check("fixture watchlist: active state, header '17 of 22 fresh' and the configurable cap stated",
      /17 of 22 fresh/.test(head) && /poll every 60 s · cap 20 \(default, configurable\)/.test(head) &&
      /engineering defaults, not validated/.test(head));
    const rows = await rowsNow(pg);
    report.rowStates = rows.map((r) => r.sym + ":" + r.state);
    check("fixture watchlist: 22 gauge rows, one per monitored name; the truncated auto names are NOT rows",
      rows.length === 22 && EX.truncated.every((s) => !rows.some((r) => r.sym === s)),
      JSON.stringify(rows.map((r) => r.sym)));
    const stateBad = Object.keys(EX.states).filter((s) => {
      const r = rows.find((x) => x.sym === s);
      return !r || r.state !== EX.states[s];
    });
    check("fixture watchlist: every row carries its designed state", stateBad.length === 0, stateBad.join(","));
    const rankSeq = rows.map((r) => rankOfCls(r.cls));
    check("fixture watchlist: rows are rank-ordered (fresh -> stale -> gap -> other) under the default proximity sort",
      rankSeq.every((v, i) => i === 0 || rankSeq[i - 1] <= v), JSON.stringify(rankSeq));
    check("fixture watchlist: the pin and the recorded position render (held names never dropped by the cap)",
      rows.some((r) => r.sym === EX.pin) && rows.some((r) => r.sym === EX.position));
    const ov = await pg.evaluate(() => {
      const notes = Array.from(document.querySelectorAll("#watchlistwrap .wl-overflow")).map((n) => n.textContent);
      return { notes, gauges: document.querySelectorAll("#watchlistwrap .wl-rg").length,
        aria: Array.from(document.querySelectorAll("#watchlistwrap .wl-rg")).every((n) => /Proximity gauge/.test(n.getAttribute("aria-label") || "")) };
    });
    report.overflow = ov.notes;
    check("fixture watchlist: the explicit overflow notes name the dropped auto names + unlock and the never-dropped protection",
      ov.notes.length === 2 &&
      /4 auto names sit beyond the 20-name cap and are not monitored:/.test(ov.notes[0]) &&
      /AEQUS, AEROFLEX, AEROPLANE, AETHER/.test(ov.notes[0]) &&
      /needs: a higher monitored cap \(config\) or a pin/.test(ov.notes[0]) &&
      /22 rows shown — 2 beyond the 20-name default cap:/.test(ov.notes[1]) &&
      /pinned and recorded-position names are never dropped by it\./.test(ov.notes[1]), JSON.stringify(ov.notes));
    check("fixture watchlist: every row carries a proximity gauge with its accessible label", ov.gauges === 22 && ov.aria, JSON.stringify({ gauges: ov.gauges }));

    await pg.locator("#watchlistwrap .wl").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(200);
    await shot(pg, "s64_product_watchlist_active_1600.png");
    await pg.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    await pg.waitForTimeout(200);
    await shot(pg, "s64_product_watchlist_lower_1600.png");

    /* pause / resume */
    const pauseSym = EX.pause.sym;
    await pg.locator(`#watchlistwrap .wl-row[data-wl-sym="${pauseSym}"] .wl-pausebtn`).click();
    await pg.waitForTimeout(250);
    const afterPause = await rowsNow(pg);
    const pausedRow = afterPause.find((r) => r.sym === pauseSym);
    const idx = afterPause.map((r) => r.sym).indexOf(pauseSym);
    const gapIdx = afterPause.map((r) => r.sym).indexOf(Object.keys(EX.states).find((s) => EX.states[s] === "gap"));
    check("fixture watchlist: Pause marks the row paused, stops its age and sinks it below the fresh/stale/gap rows",
      pausedRow && pausedRow.state === "paused" && pausedRow.cls.indexOf("is-paused") >= 0 && idx > gapIdx,
      JSON.stringify({ idx, gapIdx, cls: pausedRow && pausedRow.cls }));
    const pausedAge = await pg.locator(`#watchlistwrap .wl-row[data-wl-sym="${pauseSym}"] .wl-age`).textContent();
    check("fixture watchlist: the paused row's age cell reads 'paused' (the monitor's own polling list is untouched)", pausedAge === "paused", pausedAge);
    await shot(pg, "s64_product_watchlist_paused_1600.png");
    await pg.locator(`#watchlistwrap .wl-row[data-wl-sym="${pauseSym}"] .wl-pausebtn`).click();
    await pg.waitForTimeout(250);
    const afterResume = await rowsNow(pg);
    check("fixture watchlist: Resume restores the row to its rank (fresh block)",
      afterResume.find((r) => r.sym === pauseSym).cls.indexOf("is-fresh") >= 0);

    /* sort toggle: Age order is exact against the fixture's Python order */
    await pg.locator("#watchlistwrap .wl-sortbtn", { hasText: "Age" }).click();
    await pg.waitForTimeout(250);
    const ageOrder = (await rowsNow(pg)).map((r) => r.sym);
    const agePressed = await pg.locator("#watchlistwrap .wl-sortbtn", { hasText: "Age" }).getAttribute("aria-pressed");
    check("fixture watchlist: the Age sort re-orders exactly to the fixture's independent Python order",
      agePressed === "true" && JSON.stringify(ageOrder) === JSON.stringify(EX.sort_age),
      JSON.stringify(ageOrder));
    await pg.locator("#watchlistwrap .wl-sortbtn", { hasText: "Proximity" }).click();
    await pg.waitForTimeout(200);

    /* keyboard + readability + overflow on the active surface */
    const kb = await pg.evaluate(() => {
      const btn = document.querySelector("#watchlistwrap .wl-pausebtn");
      if (!btn) return { missing: true };
      btn.focus();
      return { tag: document.activeElement.tagName, text: document.activeElement.textContent };
    });
    check("fixture watchlist: the Pause control takes keyboard focus", !kb.missing && kb.tag === "BUTTON" && kb.text === "Pause", JSON.stringify(kb));
    await shot(pg, "s64_product_watchlist_keyboard_1600.png");
    const read = await pg.locator("#watchlistwrap").evaluate((node) => {
      const tiers = [];
      node.querySelectorAll("*").forEach((el) => {
        if (el.children.length === 0 && el.textContent && el.textContent.trim() && !el.closest("svg")) {
          tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize) });
        }
      });
      return { min: Math.min(...tiers.map((t) => t.size)), smallest: tiers.filter((t) => t.size < 9.5).slice(0, 4) };
    });
    report.readability = read;
    check("readability: every visible Watchlist text tier >= 9.5px (active state)", read.min >= 9.5, JSON.stringify(read));
    const fitAct = await pg.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      hostOverflow: (() => { const f = document.getElementById("watchlistwrap"); return f.scrollWidth <= f.clientWidth + 1; })(),
    }));
    check("1600: the active Watchlist does not overflow horizontally", fitAct.docOverflow && fitAct.hostOverflow, JSON.stringify(fitAct));

    /* feed cell active (same fixture) */
    const feedAct = await pg.locator("#feed-cell").evaluate((n) => ({ state: n.getAttribute("data-feed-state"), text: n.textContent }));
    check("fixture feed cell: active monitor status — chip DELAYED + provider + delay, '17 of 22 fresh'",
      feedAct.state === "active" && /DELAYED/.test(feedAct.text) && /fixture-replay \(not admitted\) · 15 min/.test(feedAct.text) &&
      /17 of 22 fresh/.test(feedAct.text), JSON.stringify(feedAct));
    await pg.locator("#feed-cell").screenshot({ path: path.join(OUT, "s64_product_feedcell_active_1600.png") });
    report.shots.push("s64_product_feedcell_active_1600.png");
    await p2.ctx.close();

    /* ═══ pass 2b · watchlist fixture at 1280 ══════════════════════════════════ */
    const p3 = await loadArtifact(1280, 800, injectOf(WATCH));
    await goWatchlist(p3.page);
    const fit1280 = await p3.page.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      hostOverflow: (() => { const f = document.getElementById("watchlistwrap"); return f.scrollWidth <= f.clientWidth + 1; })(),
    }));
    check("1280: the active Watchlist does not overflow horizontally", fit1280.docOverflow && fit1280.hostOverflow, JSON.stringify(fit1280));
    await p3.page.locator("#watchlistwrap .wl").scrollIntoViewIfNeeded();
    await p3.page.waitForTimeout(200);
    await shot(p3.page, "s64_product_watchlist_active_1280.png");
    await p3.ctx.close();

    /* ═══ pass 2c · health fixture (labeled) ═══════════════════════════════════ */
    const p4 = await loadArtifact(1600, 1000, injectOf(HEALTH));
    const ph = p4.page;
    await goHealth(ph);
    const hState = await ph.locator("#fh-health-live").getAttribute("data-health-state");
    const ht = await textOf(ph, "#fh-health-live");
    check("fixture health: active live-inputs section with the DELAYED chip",
      hState === "active" && /DELAYED/.test(ht), JSON.stringify({ state: hState }));
    check("fixture health: provider capability block lists actual declarations + what is NOT provided with unlocks",
      /Provider capability/.test(ht) && /fixture-replay/.test(ht) && /local-bridge/.test(ht) && /15 min/.test(ht) &&
      /research only — not admitted for operational alerts/.test(ht) && /not provided/.test(ht) &&
      /needs: admitted intraday candles/.test(ht) && /needs: an admitted depth or order-flow source/.test(ht));
    check("fixture health: rate limits are the declared config; use is NOT measured",
      /Rate limits/.test(ht) && /Poll floor/.test(ht) && /60 s per name/.test(ht) && /exponential/.test(ht) &&
      /cap 900 s/.test(ht) && /Rate-limit use: not measured/.test(ht));
    check("fixture health: last good sample + the three clocks + age against the 180 s budget",
      /Last good sample: 360ONE/.test(ht) && /Exchange/.test(ht) && /10:46:00/.test(ht) &&
      /Received/.test(ht) && /\+20 s/.test(ht) && /Cached/.test(ht) && /\+46 s/.test(ht) &&
      /within the 180 s default budget/.test(ht));
    check("fixture health: sampling gaps are expected-slot arithmetic over the watched names, gap named with clocks",
      /Sampling gaps/.test(ht) && /3PLAND/.test(ht) && /3 of 24 slots missing/.test(ht) &&
      /Longest gap: 3 samples at 3PLAND \(10:28 to 10:30\)/.test(ht));
    const obx = await ph.evaluate(() => {
      const rows = Array.from(document.querySelectorAll("#fh-health-live .fh-ob tbody tr")).map((tr) =>
        Array.from(tr.querySelectorAll("td")).map((td) => td.textContent.trim()));
      const rawLeak = ["telegram:ops-redacted-0001", "telegram:ops-redacted-0003"].some((d) =>
        document.getElementById("fh-health-live").textContent.indexOf(d) >= 0);
      return { rows, rawLeak };
    });
    check("fixture health: the redacted outbox renders 6 rows with dry-run/blocked/sent/unconfirmed/failed DISTINCT",
      obx.rows.length === 6 &&
      obx.rows[0][1].indexOf("Dry-run") >= 0 && obx.rows[1][1].indexOf("Blocked") >= 0 &&
      obx.rows[2][1].indexOf("Sent") >= 0 && obx.rows[2][3].indexOf("receipt RCPT-2026-10-02-0007") >= 0 &&
      obx.rows[3][1].indexOf("Unconfirmed") >= 0 && /not claimed as sent/.test(obx.rows[3][3]) &&
      obx.rows[4][1].indexOf("Failed") >= 0 && obx.rows[5][1].indexOf("Unconfirmed") >= 0 &&
      obx.rows.every((r) => r[2] === "••••••••") && !obx.rawLeak,
      JSON.stringify(obx.rows));
    check("fixture health: 'sent' is claimed only with its receipt; destinations never leave the redacted form",
      /Dry-run builds the message text only; blocked names its reason; Sent appears only with a receipt\./.test(ht) &&
      /Destinations are redacted\./.test(ht) && !obx.rawLeak);
    await ph.locator("#fh-health-live").scrollIntoViewIfNeeded();
    await ph.waitForTimeout(200);
    await shot(ph, "s64_product_health_active_1600.png");
    await ph.locator("#fh-health-live .fh-ob").scrollIntoViewIfNeeded();
    await ph.waitForTimeout(200);
    await shot(ph, "s64_product_health_outbox_1600.png");
    await p4.ctx.close();

    /* health error + 1280 health */
    const p5 = await loadArtifact(1600, 1000, injectOf(HEALTH_ERR));
    await goHealth(p5.page);
    const heT = await textOf(p5.page, "#fh-health-live");
    check("fixture health-error: the explicit source error is listed with its retry (never inferred)",
      /ERR_RATE_LIMITED/.test(heT) && /retry in 40 s/.test(heT) && /Last source error/.test(heT));
    await p5.page.locator("#fh-health-live").scrollIntoViewIfNeeded();
    await p5.page.waitForTimeout(200);
    await shot(p5.page, "s64_product_health_error_1600.png");
    await p5.ctx.close();

    const p6 = await loadArtifact(1280, 800, injectOf(HEALTH));
    await goHealth(p6.page);
    const fitH = await p6.page.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      hostOverflow: (() => { const f = document.getElementById("datahealthwrap"); return f.scrollWidth <= f.clientWidth + 1; })(),
    }));
    check("1280: the Health live-inputs section does not overflow horizontally", fitH.docOverflow && fitH.hostOverflow, JSON.stringify(fitH));
    await p6.page.locator("#fh-health-live").scrollIntoViewIfNeeded();
    await p6.page.waitForTimeout(200);
    await shot(p6.page, "s64_product_health_active_1280.png");
    await p6.ctx.close();

    /* ═══ pass 3 · paired reference captures (same viewports) ═════════════════ */
    for (const [width, height] of [[1600, 1000], [1280, 800]]) {
      const refCtx = await browser.newContext({ viewport: { width, height } });
      const ref = await refCtx.newPage();
      wire(ref, "ref" + width);
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(600);
      for (const ab of ["24b", "24c"]) {
        await ref.locator("#ab-" + ab).scrollIntoViewIfNeeded();
        await ref.waitForTimeout(250);
        await shot(ref, "s64_reference_" + ab + "_" + width + ".png");
      }
      if (width === 1600) {
        for (const [tag, sel] of [["wl", "#ab-24b .lv-wl"], ["ob", "#ab-24c .lv-ob"]]) {
          await ref.locator(sel).first().scrollIntoViewIfNeeded();
          await ref.waitForTimeout(220);
          await shot(ref, "s64_reference_" + tag + "_1600.png");
        }
      }
      await refCtx.close();
    }

    check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 2).join(" | "));
    check("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 2).join(" | "));
    check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 2).join(" | "));
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT, "s64_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-64 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
