/*
 * Cash/budget fixture consistency AT THE RENDER, not only in the JSON.
 *
 * Audit 2026-10-06: the Cash card visibly showed proposed risk Rs59,685 while
 * proposing nothing. cash_report() was fixed, but the SHIPPED
 * tools/s70_fixtures.json was never re-emitted, so every probe kept injecting
 * the defective document — and the test that was supposed to catch it had its
 * ck() arguments swapped, so it could never fail. This check reads what the
 * sheet actually prints for each no-proposal state.
 *
 * CLI: <node> tools/s70_cash_render_check.cjs <artifact.html> [outdir] [fixtures.json]
 */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "ux_s70fix_20261006_orch21.html");
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "orch21", "cash");
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

let pass = 0, fail = 0;
const failures = [], results = [];
function ck(name, ok, detail) {
  results.push({ name, ok: !!ok, detail: detail === undefined ? "" : String(detail) });
  if (ok) { pass++; console.log("✔ " + name + (detail !== undefined ? "  (" + detail + ")" : "")); }
  else { fail++; failures.push(name + " :: " + detail); console.log("✘ " + name + "  (" + detail + ")"); }
}

/* Every rendered rupee number on the sheet, with its label context. */
const READ_BUDGET = `
  (function(){
    const root = document.getElementById('analyst-sheet');
    if(!root) return null;
    const out = {text: root.innerText || root.textContent || '', rows: []};
    const re = /[₹]\\s*([0-9][0-9,]*)/g;
    let m;
    while((m = re.exec(out.text)) !== null){
      const s = Math.max(0, m.index - 70);
      out.rows.push({ amount: m[1], context: out.text.slice(s, m.index + m[0].length + 12).replace(/\\s+/g,' ').trim() });
    }
    out.nProposals = root.querySelectorAll('.an-card, .an-band').length;
    return out;
  })()
`;

/* A no-proposal state must not render any NON-ZERO rupee figure as risk. The
   cap and open-heat usage are legitimate; the audit's literal 59,685 as a
   *proposed* reservation is the defect. */
function parseRs(s) { return Number(String(s).replace(/,/g, "")); }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const consoleErrors = [], pageErrors = [];
  page.on("console", m => { if (m.type() === "error") consoleErrors.push(m.text()); });
  page.on("pageerror", e => pageErrors.push(String(e)));
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(800);

  async function inject(state) {
    const doc = FIX[state] || {};
    await page.evaluate((d) => {
      window.__SATMAPS_S69_PACK__ = d.pack || null;
      window.__SATMAPS_S69_REPORT__ = d.report || null;
      window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
      window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
      document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
        .forEach(n => n.parentNode && n.parentNode.removeChild(n));
      const b = document.getElementById("btn-open-briefing");
      const dot = b && b.querySelector(".an-dot");
      if (dot) dot.hidden = true;
      if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
    }, doc);
    await page.waitForTimeout(400);
    await page.evaluate(() => { if (window.SatMapsAnalyst && window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet(); });
    await page.waitForTimeout(550);
    return page.evaluate(READ_BUDGET);
  }

  /* ── control: a proposing day still shows a non-zero reservation ──────── */
  {
    const r = await inject("ready");
    const rep = FIX.ready.report || {};
    const want = parseRs(rep.risk_budget.proposed_rs);
    const shown = r.rows.some(x => parseRs(x.amount) === want && /risk|budget|propos|remaining|remaining|reserved/i.test(x.context));
    ck("CONTROL ready: the real reservation is rendered", shown, "expected " + want);
    await page.screenshot({ path: path.join(OUT, "s70_cashcheck_ready_1600.png") });
  }

  /* ── each no-proposal state must render NO proposal reservation ───────── */
  for (const state of ["cash", "budget", "zero_pack"]) {
    const doc = FIX[state] || {};
    const rep = doc.report || {};
    const nProp = (rep.proposals || []).length;
    const rb = rep.risk_budget || {};
    const cap = parseRs(rb.cap_rs || 0), used = parseRs(rb.used_rs || 0), rem = parseRs(rb.remaining_rs || 0);

    ck(state + ": fixture really has zero proposals", nProp === 0, nProp);
    ck(state + ": fixture reserves zero proposal budget", parseRs(rb.proposed_rs || 0) === 0, rb.proposed_rs);
    ck(state + ": fixture segments sum to the cap",
       Math.abs(used + parseRs(rb.proposed_rs || 0) + rem - cap) < 0.01,
       "used=" + used + " proposed=" + rb.proposed_rs + " remaining=" + rem + " cap=" + cap);

    const r = await inject(state);
    const texts = r.rows.map(x => x.amount + " | " + x.context);
    /* the audit's literal number must not appear at all in a no-proposal state */
    const offending = r.rows.filter(x => parseRs(x.amount) === 59685);
    ck(state + ": RENDERED sheet does not show the audit's Rs59,685", offending.length === 0,
       offending.map(x => x.context).join(" ;; ") || "none");

    /* remaining must be rendered as cap - used, not as a proposed reservation */
    const remShown = r.rows.some(x => parseRs(x.amount) === rem && /remaining|left|available/i.test(x.context));
    ck(state + ": rendered remaining matches cap - used (" + rem + ")", remShown,
       texts.slice(0, 8).join(" ;; "));

    /* no proposal cards at all */
    ck(state + ": rendered sheet shows no proposal card", r.nProposals === 0, r.nProposals);

    await page.screenshot({ path: path.join(OUT, "s70_cashcheck_" + state + "_1600.png") });
  }

  ck("no page errors", pageErrors.length === 0, pageErrors.join(" | "));
  ck("no console errors", consoleErrors.length === 0, consoleErrors.join(" | "));

  await browser.close();
  fs.writeFileSync(path.join(OUT, "s70_cash_render_report.json"),
    JSON.stringify({ artifact, at: new Date().toISOString(), pass, fail, failures, results, consoleErrors, pageErrors }, null, 1));
  console.log("\npass=" + pass + " fail=" + fail);
  console.log("report: " + path.join(OUT, "s70_cash_render_report.json"));
  process.exit(fail ? 1 : 0);
})();
