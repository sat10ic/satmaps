"use strict";
/* S-63 cold desktop review of the ACTUAL staged artifact, paired with the reference
 * artboards design/previews/newsprint_live_llm.html (guide §8 / screens 24a–24c).
 *
 * Passes:
 *   1. no-store pass (REAL clock): the artifact as built — the TODAY EOD stamp with its
 *      dated tooltip, the drawer facet's calm disabled state directly under PLAN, plan
 *      conservation, no global LIVE label, readability floor;
 *   2. fixture passes (labeled; store injected + fixed clock): each designed state from
 *      tools/live_shortlist/fixtures/s63_fixture_docs.json — the same documents the model
 *      fixtures use, built through the real adapter/states/analytics code — asserting the
 *      facet state, the TODAY watch stamp replacement (fresh + stale variants), keyboard
 *      focus, and true-viewport captures at 1600 (+1280 for the key states);
 *   3. paired reference captures of the preview artboards at the same viewports.
 * Report + shots -> views/audit/s63/. No remote requests; no page writes.
 *
 * Usage: node tools/s63_cold_review.cjs <artifact.html> [fixtures.json]
 * Attribution-ID: attr-satmaps-s63-observation-facet-20261005-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s63");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s63_observation_facet_20261005_hermes_sub01.html");
const fixturesPath = process.argv[3] || path.join(REPO, "tools", "live_shortlist", "fixtures", "s63_fixture_docs.json");
const reference = path.join(REPO, "design", "previews", "newsprint_live_llm.html");
const FIX = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const SYM = FIX.symbol;
const report = { artifact: path.basename(artifact), fixtures: path.basename(fixturesPath), symbol: SYM,
  checks: [], failures: [], shots: [], consoleErrors: [], pageErrors: [], remoteRequests: [], readability: null,
  payload: null, fixtureStates: [] };
const check = (name, ok, detail) => {
  report.checks.push({ name, ok, detail: detail === undefined ? null : detail });
  if (!ok) report.failures.push(name + (detail ? " :: " + detail : ""));
  process.stdout.write((ok ? "PASS " : "FAIL ") + name + (ok || !detail ? "" : " :: " + detail) + "\n");
};

/* ---- payload reader (single-line const DATA = window.DATA = {...};) -------- */
function payload(file) {
  const text = fs.readFileSync(file, "utf8");
  const marker = text.indexOf("const DATA = window.DATA = ");
  const start = text.indexOf("{", marker >= 0 ? marker : text.indexOf("window.DATA = "));
  let depth = 0, instr = false, esc = false, end = -1;
  for (let i = start; i < text.length; i++) {
    const ch = text[i];
    if (instr) { if (esc) esc = false; else if (ch === "\\") esc = true; else if (ch === '"') instr = false; }
    else if (ch === '"') instr = true;
    else if (ch === "{") depth += 1;
    else if (ch === "}") { depth -= 1; if (depth === 0) { end = i + 1; break; } }
  }
  return JSON.parse(text.slice(start, end));
}
const data = payload(artifact);
const cols = data.rows.cols;
const rowRec = data.rows.data.find((r) => r[cols.indexOf("s")] === SYM);
const rowObj = rowRec ? Object.fromEntries(cols.map((c, i) => [c, rowRec[i]])) : null;
report.payload = rowObj ? { symbol: SYM, px: rowObj.px, planPivot: rowObj.planPivot, planStop: rowObj.planStop,
  planTarget: rowObj.planTarget, atrp20: rowObj.atrp20, adr20: rowObj.adr20, session: data.session } : null;
const eodPct = rowObj ? ((rowObj.planPivot - rowObj.px) / rowObj.px) * 100 : null;
const atrRupees = rowObj ? (rowObj.atrp20 / 100) * rowObj.px : null;
const freshScenario = FIX.scenarios.find((s) => s.id === "fresh");
const staleScenario = FIX.scenarios.find((s) => s.id === "stale");
const freshObs = freshScenario.doc.observations[freshScenario.doc.observations.length - 1];
const watchAtr = (freshObs.ltp - FIX.levels.trigger) / atrRupees;

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const shot = async (page, name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };
  const wire = (page, tag) => {
    page.setDefaultTimeout(90000);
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
  const openDrawerFor = async (page) => {
    await page.evaluate((sym) => { window.openDrawer(sym); }, SYM);
    await page.locator("#d-obs-facet").waitFor({ state: "visible", timeout: 30000 });
    await page.waitForTimeout(250);
  };
  const closeDrawerNow = async (page) => {
    await page.evaluate(() => { if (typeof window.closeDrawer === "function") window.closeDrawer(); });
    await page.waitForTimeout(200);
  };
  const gotoToday = async (page) => {
    await page.locator("#nav-today").click();
    const plansTab = page.locator("#today-rail-tab-plans");   // O1 Moves / Plans rail tabs
    if (await plansTab.count()) await plansTab.click();
    await page.locator("#today .today-p-row").first().waitFor({ state: "visible", timeout: 30000 });
    await page.waitForTimeout(250);
  };
  const facetScroll = async (page, selector) => { await page.locator(selector).first().scrollIntoViewIfNeeded(); await page.waitForTimeout(200); };

  try {
    /* ═══ pass 1 · no store (REAL clock) ═══════════════════════════════════ */
    const p1 = await loadArtifact(1600, 1000);
    const page = p1.page;
    await gotoToday(page);

    const eod = await page.evaluate((sym) => {
      const row = document.querySelector(`#today .today-p-row[data-sym="${sym}"]`);
      if (!row) return { missing: true };
      const stamp = row.querySelector(".p-trig-stamp, .p-withheld-stamp, .p-watch-stamp");
      return {
        stampText: stamp ? stamp.textContent : null,
        stampClass: stamp ? stamp.className : null,
        stampTitle: stamp ? stamp.title : null,
        watchCount: document.querySelectorAll(".p-watch-stamp").length,
        plan: (typeof window.planFor === "function") ? (() => { const pl = window.planFor(DATA.rows.find((r) => r.s === sym)); return pl ? { withheld: !!pl.withheld, pivot: pl.lv ? pl.lv.pivot : null, stop: pl.lv ? pl.lv.stop : null } : null; })() : null,
      };
    }, SYM);
    check("no store: the TODAY row keeps the EOD distance stamp (dated in its tooltip)",
      !eod.missing && eod.stampClass === "p-trig-stamp" &&
      eod.stampText === (eodPct >= 0 ? "+" : "") + eodPct.toFixed(1) + "% TO TRIGGER" &&
      new RegExp("dated " + data.session).test(String(eod.stampTitle)) && eod.watchCount === 0,
      JSON.stringify(eod));
    await facetScroll(page, `#today .today-p-row[data-sym="${SYM}"]`);
    await shot(page, "s63_product_today_eod_stamp_1600.png");

    await openDrawerFor(page);
    const facet = page.locator("#d-obs-facet");
    const disabled = await facet.evaluate((node) => ({
      state: node.getAttribute("data-obs-state"),
      text: node.textContent,
      afterPlan: (() => { const plan = document.getElementById("drawer-plan"); return plan && plan.nextElementSibling ? plan.nextElementSibling.id : null; })(),
      hidden: node.hidden,
    }));
    check("no store: the facet sits directly under the unchanged PLAN section and renders the calm disabled state",
      disabled.afterPlan === "d-obs-facet" && disabled.state === "disabled" && disabled.hidden === false &&
      /monitor disabled/.test(disabled.text) && /State unavailable: monitor disabled/.test(disabled.text) &&
      /complete without the monitor/.test(disabled.text), JSON.stringify({ afterPlan: disabled.afterPlan, state: disabled.state }));
    const planConservation = await page.evaluate((sym) => {
      const pl = window.planFor(DATA.rows.find((r) => r.s === sym));
      const entry = document.getElementById("d-plan-entry-val");
      const stop = document.getElementById("d-plan-stop-val");
      return { pivot: pl.lv.pivot, stop: pl.lv.stop, entryText: entry ? entry.textContent : null, stopText: stop ? stop.textContent : null };
    }, SYM);
    check("no store: the PLAN section above the facet is untouched (drawer plan values intact)",
      planConservation.entryText.indexOf(planConservation.pivot.toFixed(2)) >= 0 &&
      planConservation.stopText.indexOf(planConservation.stop.toFixed(2)) >= 0,
      JSON.stringify(planConservation));
    await facetScroll(page, "#d-obs-facet");
    await shot(page, "s63_product_drawer_disabled_1600.png");

    const liveScan = await page.evaluate(() => {
      const facet = document.getElementById("d-obs-facet");
      const stamps = Array.from(document.querySelectorAll(".p-trig-stamp, .p-watch-stamp")).map((s) => s.textContent);
      const masthead = document.querySelector("header.map-header");
      const scope = (facet ? facet.textContent : "") + " " + stamps.join(" ") + " " + (masthead ? masthead.textContent : "");
      return { hits: (scope.match(/\bLIVE\b/g) || []).length, facetHasLive: /\bLIVE\b/.test(facet ? facet.textContent : "") };
    });
    check("no global LIVE label anywhere on the observation surfaces (facet / stamps / masthead)", liveScan.hits === 0, JSON.stringify(liveScan));
    await p1.ctx.close();

    /* ═══ pass 2 · fixture states (store injected + fixed clock, labeled) ═══ */
    const stateAssert = {
      fresh: (t) => /24 of 24 valid/.test(t) && /within the 180 s default budget/.test(t) && /Proximity gauge/.test(t),
      stale: (t) => /over the 180 s default budget/.test(t),
      gap: (t) => /longest gap 3 samples/.test(t) && /no break can be witnessed|Pairing across a gap is broken/.test(t),
      "first-above": (t) => /first seen above, not a witnessed crossing/.test(t),
      break: (t) => /WITNESSED CROSSING/.test(t),
      invalidation: (t) => /Below invalidation/.test(t),
      error: (t) => /ERR_RATE_LIMITED/.test(t) && /retry in 40 s/.test(t),
      "missing-identity": (t) => /series identity missing/.test(t) && /needs: exact series \/ instrument match/.test(t),
      closed: (t) => /Market closed/.test(t),
      replay: (t) => /Replay · not today's market/.test(t),
      "dry-run": (t) => /Dry-run/.test(t) && /not claimed as sent|not sent/.test(t),
    };
    const statesWanted = ["fresh", "stale", "gap", "first-above", "break", "invalidation", "error", "missing-identity", "closed", "replay", "dry-run"];
    for (const id of statesWanted) {
      const sc = FIX.scenarios.find((s) => s.id === id);
      const inject = {
        fn: (arg) => {
          window.LIVE_SHORTLIST = arg.doc;
          const fixed = arg.now;
          Date.now = () => fixed;                       // labeled fixture clock (staging only)
          window.__S63_FIXED_CLOCK = fixed;
        },
        arg: { doc: sc.doc, now: Date.parse(sc.now_iso) },
      };
      const pass = await loadArtifact(1600, 1000, inject);
      const pg = pass.page;
      if (id === "fresh" || id === "stale") {
        await gotoToday(pg);
        const stamp = await pg.evaluate((sym) => {
          const row = document.querySelector(`#today .today-p-row[data-sym="${sym}"]`);
          const s = row ? row.querySelector(".p-trig-stamp, .p-watch-stamp, .p-withheld-stamp") : null;
          return { text: s ? s.textContent : null, cls: s ? s.className : null, title: s ? s.title : null,
                   count: row ? row.querySelectorAll(".p-trig-stamp, .p-watch-stamp").length : 0 };
        }, SYM);
        if (id === "fresh") {
          check("fixture fresh: the ONE TODAY stamp is replaced by WATCH · distance · age (valid dated observation)",
            stamp.cls === "p-watch-stamp" && /^WATCH · [−-]0\.4 ATR · 2m$/.test(stamp.text) && stamp.count === 1 &&
            /Last recorded price/.test(stamp.title) && /dated 2026-10-01/.test(stamp.title),
            JSON.stringify(stamp));
        } else {
          check("fixture stale: the watch stamp keeps its text and flips to the hatched stale variant",
            stamp && stamp.cls === "p-watch-stamp is-stale" && /^WATCH · [−-]0\.4 ATR · 7m$/.test(stamp.text), JSON.stringify(stamp));
        }
        await facetScroll(pg, `#today .today-p-row[data-sym="${SYM}"]`);
        await shot(pg, "s63_product_today_watch_stamp" + (id === "stale" ? "_stale" : "") + "_1600.png");
      }
      await openDrawerFor(pg);
      const got = await pg.locator("#d-obs-facet .obsf").evaluate((node) => ({
        state: node.getAttribute("data-obs-state"), text: node.textContent,
        reduced: node.getAttribute("data-reduced-motion"),
        hostState: (() => { const h = document.getElementById("d-obs-facet"); return h ? h.getAttribute("data-obs-state") : null; })(),
      }));
      const wantState = sc.expect.state;
      const okState = got.state === wantState || (id === "dry-run" && got.state === "fresh");
      const okCopy = stateAssert[id] ? stateAssert[id](got.text) : true;
      check("fixture " + id + ": facet state '" + got.state + "' with the designed copy",
        okState && okCopy, JSON.stringify({ state: got.state, want: wantState }));
      report.fixtureStates.push({ id, state: got.state, reducedMotion: got.reduced });
      await facetScroll(pg, "#d-obs-facet");
      await shot(pg, "s63_product_facet_" + id.replace(/-/g, "_") + "_1600.png");
      if (id === "fresh" || id === "break") {
        await facetScroll(pg, ".obsf-ribwrap");
        await shot(pg, "s63_product_facet_" + id.replace(/-/g, "_") + "_lower_1600.png");
      }
      if (id === "fresh") {
        check("the facet host carries data-obs-state for probes (host + section)", got.hostState === "fresh", String(got.hostState));
        // keyboard: the facet's own control takes focus and stays visible
        const kb = await pg.evaluate(() => {
          const btn = document.querySelector("#d-obs-facet .obsf-btn");
          if (!btn) return { missing: true };
          btn.focus();
          return { tag: document.activeElement.tagName, text: document.activeElement.textContent };
        });
        check("fixture fresh: the facet control takes keyboard focus (Observed path)", !kb.missing && kb.tag === "BUTTON" && kb.text === "Observed path", JSON.stringify(kb));
        await shot(pg, "s63_product_facet_keyboard_1600.png");
        // readability floor on the facet's own surfaces
        const read = await pg.locator("#d-obs-facet").evaluate((node) => {
          const tiers = [];
          node.querySelectorAll("*").forEach((el) => {
            if (el.children.length === 0 && el.textContent && el.textContent.trim() && !el.closest("svg")) {
              tiers.push({ cls: String(el.className) || el.tagName, size: parseFloat(getComputedStyle(el).fontSize) });
            }
          });
          const svgText = node.querySelector("svg text");
          return { min: Math.min(...tiers.map((t) => t.size)), smallest: tiers.filter((t) => t.size < 9.5).slice(0, 4),
                   svgSize: svgText ? parseFloat(getComputedStyle(svgText).fontSize) : null };
        });
        report.readability = read;
        check("readability: every visible facet text tier >= 9.5px (SVG text included)",
          read.min >= 9.5 && (read.svgSize === null || read.svgSize >= 9.5), JSON.stringify(read));
        const fit1600 = await pg.locator("#d-obs-facet").evaluate((node) => ({ scroll: node.scrollWidth, client: node.clientWidth }));
        check("1600: the facet does not overflow its section horizontally", fit1600.scroll <= fit1600.client + 1, JSON.stringify(fit1600));
      }
      await pass.ctx.close();
    }

    /* ═══ 1280 pass (fresh + disabled + break) ═════════════════════════════ */
    for (const id of ["fresh", "break"]) {
      const sc = FIX.scenarios.find((s) => s.id === id);
      const inject = { fn: (arg) => { window.LIVE_SHORTLIST = arg.doc; const fixed = arg.now; Date.now = () => fixed; }, arg: { doc: sc.doc, now: Date.parse(sc.now_iso) } };
      const pass = await loadArtifact(1280, 800, inject);
      await openDrawerFor(pass.page);
      await pass.page.waitForTimeout(700);   // let the drawer morph settle before measuring
      const fit = await pass.page.evaluate(() => ({
        docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
        facetOverflow: (() => { const f = document.getElementById("d-obs-facet"); return f.scrollWidth <= f.clientWidth + 1; })(),
      }));
      check("1280 " + id + ": no horizontal overflow (document + facet)", fit.docOverflow && fit.facetOverflow, JSON.stringify(fit));
      await facetScroll(pass.page, "#d-obs-facet");
      await shot(pass.page, "s63_product_facet_" + id + "_1280.png");
      await pass.ctx.close();
    }
    {
      const pass = await loadArtifact(1280, 800);
      await openDrawerFor(pass.page);
      await facetScroll(pass.page, "#d-obs-facet");
      await shot(pass.page, "s63_product_drawer_disabled_1280.png");
      await pass.ctx.close();
    }

    /* ═══ pass 3 · paired reference captures (same viewports) ══════════════ */
    for (const [width, height] of [[1600, 1000], [1280, 800]]) {
      const refCtx = await browser.newContext({ viewport: { width, height } });
      const ref = await refCtx.newPage();
      wire(ref, "ref" + width);
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(500);
      for (const ab of ["24a", "24b", "24c"]) {
        await ref.locator("#ab-" + ab).scrollIntoViewIfNeeded();
        await ref.waitForTimeout(250);
        await shot(ref, "s63_reference_" + ab + "_" + width + ".png");
      }
      /* 24a's facet blocks, one viewport each, so the product captures pair 1:1 */
      for (const [tag, sel] of [["cov", "#ab-24a .lv-cov"], ["rib", "#ab-24a .lv-rib"], ["ev", "#ab-24a .lv-ev"]]) {
        await ref.locator(sel).first().scrollIntoViewIfNeeded();
        await ref.waitForTimeout(220);
        await shot(ref, "s63_reference_24a_" + tag + "_" + width + ".png");
      }
      await refCtx.close();
    }

    check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 2).join(" | "));
    check("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 2).join(" | "));
    check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 2).join(" | "));
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT, "s63_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-63 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
