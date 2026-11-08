/* S-70 cold review — browser probe over the staging artifact.
 * Verifies the four surfaces and every design-§9 state against the REAL page:
 * masthead button (+freshness dot rule), briefing sheet, ONE Moves link, the
 * drawer Analyst row, the Health block, plus the keyboard/Escape path and the
 * no-network / no-timer static proof. States come from LABELED fixtures injected
 * in-page (never written into the artifact).
 * Screenshots are TRUE VIEWPORT at 1600 and 1280; reference captures come from
 * design/previews/newsprint_analyst.html at the same viewports.
 * CLI: <codex-node> tools/s70_cold_review.cjs <artifact.html> [outdir] [fixtures.json]
 */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s70_analyst_briefing_20261005_orch01.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70");
fs.mkdirSync(OUT, { recursive: true });
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
const REF = path.join(REPO, "design", "previews", "newsprint_analyst.html");

const report = { artifact: path.basename(artifact), checks: [], failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [] };
function ck(name, cond, detail) {
  report.checks.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail).slice(0, 220) });
  if (!cond) report.failures.push(name + (detail !== undefined ? " :: " + String(detail).slice(0, 220) : ""));
}

/* inject one labeled fixture state, then let the module's own boot re-attach */
async function inject(page, key) {
  const d = FIX[key];
  /* Swap the document, then REMOVE the surfaces that read from it. boot()'s mount
     steps are idempotent-by-existence, so they would leave the previous state's
     text in place — that is why the Moves link and the Health block kept reading
     "off" after a `ready` injection. Clearing them makes boot() re-render. */
  await page.evaluate((doc) => {
    window.__SATMAPS_S69_PACK__ = doc.pack || null;
    window.__SATMAPS_S69_REPORT__ = doc.report || null;
    window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach((n) => n.parentNode && n.parentNode.removeChild(n));
    const b = document.getElementById("btn-open-briefing");
    const dot = b && b.querySelector(".an-dot");
    if (dot) dot.hidden = true;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, d);
  await page.waitForTimeout(320);
}

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });

  /* ── A. module present + product OFF by default (no pack in the artifact) ── */
  ck("window.SatMapsAnalyst present", await page.evaluate(() => !!window.SatMapsAnalyst));
  const offState = await page.evaluate(() => window.SatMapsAnalyst.resolveState().state);
  ck("product ships OFF (no pack injected)", offState === "off", offState);
  ck("no pack data written into the artifact", !/__SATMAPS_S69_PACK__\s*=\s*\{/.test(fs.readFileSync(artifact, "utf8").slice(0, 400000)));

  /* ── B. masthead button + dot rule (OFF -> no dot) ──────────────────────── */
  await page.waitForTimeout(600);
  const btn = await page.evaluate(() => {
    const b = document.getElementById("btn-open-briefing");
    if (!b) return null;
    const d = b.querySelector(".an-dot");
    return { text: b.textContent.trim(), title: b.title, dotHidden: d ? d.hidden : null };
  });
  ck("masthead Briefing button exists", !!btn, JSON.stringify(btn));
  if (btn) {
    ck("button label is 'Briefing'", btn.text.indexOf("Briefing") >= 0, btn.text);
    ck("OFF state shows no freshness dot", btn.dotHidden === true, btn.dotHidden);
  }

  /* ── C. the OFF sheet: named refusal, no dummy ─────────────────────────── */
  await page.evaluate(() => document.getElementById("btn-open-briefing").click());
  await page.waitForTimeout(500);
  const offSheet = await page.evaluate(() => {
    const s = document.getElementById("analyst-sheet");
    if (!s) return null;
    const t = s.textContent;
    return {
      hasStamp: /ASSISTANT OFF/.test(t),
      refusal: /the assistant is off/i.test(t),
      noDummy: !/DUMMY/.test(t),
      locked: /PROPOSAL · NOT AN ORDER/.test(t),
      focusInSheet: s.contains(document.activeElement),
    };
  });
  ck("OFF sheet renders", !!offSheet);
  ck("OFF sheet stamps ASSISTANT OFF", offSheet && offSheet.hasStamp);
  ck("OFF sheet gives the named refusal", offSheet && offSheet.refusal);
  ck("OFF sheet has no dummy content", offSheet && offSheet.noDummy);
  ck("OFF sheet keeps the PROPOSAL · NOT AN ORDER lock", offSheet && offSheet.locked);
  ck("close button takes focus", offSheet && offSheet.focusInSheet);
  await page.screenshot({ path: path.join(OUT, "s70_product_off_1600.png") });
  await page.keyboard.press("Escape");
  await page.waitForTimeout(300);
  ck("Escape closes the sheet", await page.evaluate(() => !document.getElementById("analyst-sheet")));

  /* ── D. every design-§9 state, injected ─────────────────────────────────── */
  const states = [
    ["ready", "PROPOSAL · NOT AN ORDER", true],
    ["generating", "GENERATING", false],
    ["stale", "OUT OF DATE", false],
    ["withheld", "CLAIM WITHHELD", false],
    ["budget", "OVER BUDGET", false],
    ["unavailable", "UNAVAILABLE", false],
    ["cash", "Cash", false],   // Cash renders, but by design has NO proposals
    ["empty", "NO REPORT YET", false],
  ];
  for (const [key, word, isReady] of states) {
      await inject(page, key);
      /* `d` lives in Node, not in the page — reading it inside page.evaluate's
         function body was a scope error ("d is not defined"), not a product bug. */
      await page.evaluate((ov) => window.SatMapsAnalyst.openSheet({ override: ov || null }), FIX[key].override || null);
    await page.waitForTimeout(420);
    const t = await page.evaluate(() => {
      const s = document.getElementById("analyst-sheet");
      if (!s) return "";
      const cards = s.querySelectorAll(".an-card").length;
      const ticks = s.querySelectorAll(".an-pb-tick").length;
      const drawn = s.querySelectorAll(".an-planbar:not(.is-empty)").length;
      return s.textContent + "||cards=" + cards + "|ticks=" + ticks + "|drawn=" + drawn;
    });
    const [body, nums] = t.split("||");
    ck(`${key}: sheet prints '${word}'`, body.indexOf(word) >= 0, body.slice(0, 160));
    ck(`${key}: no DUMMY token`, !/DUMMY/.test(body));
    ck(`${key}: keeps PROPOSAL · NOT AN ORDER`, /PROPOSAL · NOT AN ORDER/.test(body));
    if (isReady) {
      const cards = +(nums.match(/cards=(\d+)/) || [0, 0])[1];
      const ticks = +(nums.match(/ticks=(\d+)/) || [0, 0])[1];
      const drawn = +(nums.match(/drawn=(\d+)/) || [0, 0])[1];
      ck(`${key}: proposal cards render`, cards === 4, cards);
      ck(`${key}: every drawn bar has 3 ticks`, ticks === drawn * 3, (ticks, drawn));
      ck(`${key}: UNCALIBRATED with n, no rate`, /UNCALIBRATED/.test(body) && /n=0/.test(body) && !/%\s*of\s*\d+\s*reached/.test(body));
      ck(`${key}: generated text is stamped`, /GENERATED TEXT/.test(body));
      ck(`${key}: down-only ceiling stated`, /down-only/.test(body) && /ceiling ×1\.00/.test(body));
      ck(`${key}: engine vs assistant quantities separate`, /engine 375 sh/.test(body) && /assistant ×0\.60 = 225 sh/.test(body));
      ck(`${key}: conflict line present`, /CONFLICT · engine vs assistant/.test(body));
      ck(`${key}: budget segments named`, /used .*₹1,200/.test(body) && /proposed ₹59,685/.test(body) && /remaining ₹39,115/.test(body));
      ck(`${key}: frozen decisions carry their refusals`, /calibration: not decided/.test(body) && /spend cap: not set/.test(body));
      if (key === "ready") await page.screenshot({ path: path.join(OUT, "s70_product_ready_1600.png") });
      if (key === "cash") ck("cash: no proposals is the valid answer", /Posture is Cash/.test(body) && /Nothing is missing/.test(body));
    } else {
      ck(`${key}: renders no proposal card`, +(nums.match(/cards=(\d+)/) || [0, 0])[1] === 0);
    }
    if (["generating", "withheld", "cash"].includes(key)) {
      await page.screenshot({ path: path.join(OUT, `s70_product_${key}_1600.png`) });
    }
    await page.evaluate(() => window.SatMapsAnalyst.closeSheet());
    await page.waitForTimeout(200);
  }

  /* ── E. Accept appends to the journal and arms nothing ──────────────────── */
  await inject(page, "ready");
  await page.evaluate((ov) => window.SatMapsAnalyst.openSheet({ override: ov || null }), FIX.ready.override || null);
  await page.waitForTimeout(400);
  const before = await page.evaluate(() => window.SatMapsAnalyst.journal().length);
  await page.evaluate(() => document.querySelector(".an-btn-accept").click());
  await page.waitForTimeout(250);
  const jrec = await page.evaluate(() => {
    const j = window.SatMapsAnalyst.journal();
    const r = j[j.length - 1] || {};
    return { n: j.length, action: r.action, consent: r.consent, is_fill: r.is_fill, is_order: r.is_order, arms_alert: r.arms_alert, snap: r.plan_snapshot || null };
  });
  ck("Accept appends exactly one journal row", jrec.n === before + 1, (before, jrec.n));
  ck("journal row: accept + consent=proposal-not-order", jrec.action === "accept" && jrec.consent === "accepted_as_proposal_not_order", JSON.stringify(jrec).slice(0, 160));
  ck("journal row: no fill, no order, nothing armed", jrec.is_fill === false && jrec.is_order === false && jrec.arms_alert === false, JSON.stringify(jrec).slice(0, 160));
  ck("journal row carries an immutable engine snapshot", jrec.snap && jrec.snap.stop === 1290 && jrec.snap.entry === 1488.8, JSON.stringify(jrec.snap).slice(0, 160));
  await page.evaluate(() => document.querySelector(".an-btn-dismiss").click());
  await page.waitForTimeout(200);
  ck("Dismiss appends too (append-only)", await page.evaluate(() => window.SatMapsAnalyst.journal().length) === before + 2);
  await page.evaluate(() => window.SatMapsAnalyst.closeSheet());

    /* ── F. ONE Moves link, drawer row, Health block ────────────────────────── */
    /* Inject `ready` explicitly: the state loop above leaves the LAST state loaded
       (cash), whose document has no proposals, so the Moves link and the Health
       block would legitimately read "off"/unavailable and the probe would blame
       the product for its own leftover fixture. */
    await inject(page, "ready");
    await page.waitForTimeout(600);
    const surfaces = await page.evaluate(() => {
    const links = document.querySelectorAll('[data-role="analyst-moves-link"]');
    const rows = document.querySelectorAll('[data-role="analyst-drawer-row"]');
    return { links: links.length, linkText: links[0] ? links[0].textContent : null, rows: rows.length };
  });
  ck("exactly ONE moves link (no new TODAY panel)", surfaces.links === 1, surfaces.links);
  ck("moves link is one line naming posture", /^Assistant: \d+ proposals · posture Selective/.test(surfaces.linkText || ""), surfaces.linkText);

  const drawerText = await page.evaluate(() => {
    const r = document.querySelector('[data-role="analyst-drawer-row"]');
    if (!r) return null;
    r.scrollIntoView();
    return r.textContent;
  });
  ck("drawer row renders under PLAN", !!drawerText, drawerText);
  if (drawerText) await page.screenshot({ path: path.join(OUT, "s70_product_drawer_row_1600.png") });

  const health = await page.evaluate(() => {
    const h = document.querySelector('[data-role="analyst-health"]');
    return h ? h.textContent : null;
  });
  ck("Health block renders model/cost/rejections", !!health && /model: stub-echo-1/.test(health), (health || "").slice(0, 140));
  ck("Health names the zero spend instead of a bare 0", !!health && /spend: ₹0 · no provider is admitted/.test(health), (health || "").slice(0, 140));
  ck("Health carries the frozen refusals", !!health && /spend cap: not set/.test(health) && /calibration endpoint\/horizon\/tolerance: not decided/.test(health));

  /* ── G. 1280 viewport + keyboard reachability ──────────────────────────── */
  await page.setViewportSize({ width: 1280, height: 900 });
  await inject(page, "ready");
  await page.evaluate((ov) => window.SatMapsAnalyst.openSheet({ override: ov || null }), FIX.ready.override || null);
  await page.waitForTimeout(420);
  const kb = await page.evaluate(() => {
    const s = document.getElementById("analyst-sheet");
    return {
      overflow: s ? s.scrollWidth > window.innerWidth + 2 : null,
      focusables: s ? s.querySelectorAll("button, a[href]").length : 0,
      closeFocused: s ? s.contains(document.activeElement) : false,
    };
  });
  ck("sheet does not overflow at 1280", kb.overflow === false, JSON.stringify(kb));
  ck("sheet has focusable controls (keyboard reachable)", kb.focusables >= 2, kb.focusables);
  ck("focus lands inside the sheet", kb.closeFocused);
  await page.screenshot({ path: path.join(OUT, "s70_product_ready_1280.png") });

  /* ── H. reference captures at the same viewports ────────────────────────── */
  if (fs.existsSync(REF)) {
    const rctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
    const rpage = await rctx.newPage();
    await rpage.goto(URLF(REF), { waitUntil: "load", timeout: 120000 });
    await rpage.waitForTimeout(2500);
    await rpage.screenshot({ path: path.join(OUT, "s70_reference_analyst_1600.png") });
    await rpage.setViewportSize({ width: 1280, height: 900 });
    await rpage.waitForTimeout(900);
    await rpage.screenshot({ path: path.join(OUT, "s70_reference_analyst_1280.png") });
    await rctx.close();
    ck("paired reference captures written", fs.existsSync(path.join(OUT, "s70_reference_analyst_1600.png")));
  } else {
    ck("reference artboard present", false, REF);
  }

  /* ── I. readability floor (no visible tier below the product hint tier) ──── */
  const small = await page.evaluate(() => {
    const s = document.getElementById("analyst-sheet");
    if (!s) return [];
    const out = [];
    s.querySelectorAll("*").forEach((e) => {
      const fs2 = parseFloat(getComputedStyle(e).fontSize);
      if (e.textContent && e.children.length === 0 && e.textContent.trim() && fs2 < 9.5) {
        out.push((fs2 + "px " + e.textContent.trim().slice(0, 40)));
      }
    });
    return out.slice(0, 10);
  });
  ck("no visible text below the 9.5px floor", small.length === 0, small.join(" | "));

  ck("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 3).join(" | "));
  ck("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 3).join(" | "));
  ck("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 3).join(" | "));

  report.checks.forEach((c) => console.log((c.ok ? "PASS  " : "FAIL  ") + c.name + (c.ok || !c.detail ? "" : " :: " + c.detail)));
  console.log(`S-70 cold review: ${report.checks.filter((c) => c.ok).length}/${report.checks.length} checks PASS`);
  fs.writeFileSync(path.join(OUT, "s70_cold_review_report.json"), JSON.stringify(report, null, 1));
  await browser.close();
  process.exit(report.failures.length === 0 ? 0 : 1);
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });