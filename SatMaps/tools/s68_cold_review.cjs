"use strict";
/* S-68 cold desktop review of the ACTUAL staged artifact, paired with the reference
 * artboards design/previews/newsprint_live_llm.html (#ab-25b screener draft,
 * #ab-25c EP catalyst annotation, #ab-25d Lab explain) — guide §8 / screens 25b-25d.
 *
 * Passes:
 *   1. no-service pass (REAL clock, the product default): EVERY disclosure surface
 *      (stock drawer / theme drawer / IPO detail / EP event / Record / Lab result)
 *      plus the Ctrl-K "Explain <symbol>" shortcut opens through the ONE assistant
 *      module and resolves to the S-66 recorded-default OFF refusal; keyboard entry;
 *      readability floor; no overflow.
 *   2. fixture passes (labeled service injected through the ONE service): every
 *      surface renders its own document; the Screener draft flow (draft -> edit ->
 *      Accept -> deterministic evaluator counts equal a direct evaluate() call);
 *      the EP annotation flow (quoted provenance, UNREVIEWED, review recorded,
 *      checklist unchanged before review); the Lab verdict conservation; 1280.
 *   3. paired reference captures of the 25b/25c/25d artboards at the same viewports.
 *
 * Report + shots -> views/audit/s68/. No remote requests; no page writes.
 *
 * Usage: node tools/s68_cold_review.cjs <artifact.html> [fixtures.json]
 * Attribution-ID: attr-satmaps-s68-explain-drafting-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s68");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s68_explain_drafting_20261005_hermes_sub01.html");
const fixturesPath = process.argv[3] || path.join(REPO, "tools", "s68_surface_docs.json");
const reference = path.join(REPO, "design", "previews", "newsprint_live_llm.html");
const SYM = "AARTIPHARM";
const FIX = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const report = {
  artifact: path.basename(artifact), artifactSha256: crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex"),
  artifactBytes: fs.statSync(artifact).size,
  fixtures: path.basename(fixturesPath), checks: [], failures: [], shots: [],
  consoleErrors: [], pageErrors: [], remoteRequests: [], readability: {}, guards: {},
};
const check = (name, ok, detail) => {
  report.checks.push({ name, ok, detail: detail === undefined ? null : detail });
  if (!ok) report.failures.push(name + (detail ? " :: " + detail : ""));
  process.stdout.write((ok ? "PASS " : "FAIL ") + name + (ok || !detail ? "" : " :: " + detail) + "\n");
};
const norm = (s) => String(s || "").replace(/\s+/g, "");

const GUARDS = [
  "window.SATMapsAssistant = Object.freeze", "s68-1.0", "window.SATMapsScreenerDraft",
  "renderAnnotation", "explain.ep-annotation", "explain.screener-draft",
  "Candidate catalyst annotation", "Controlled catalogue",
  "Only your Accept can mark a row Known, and only with a dated primary source.",
  "exp-ann", "sd-rule", "sd-accept",
  "window.SATMapsNeeded", "gate-clrange-hint", "Above 50 DMA", "TO TRIGGER",
  "The close must be at least 55% of the way from the day's low to its high",
  "No plan; no stop check is available.",
];

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const shot = async (page, name) => { await page.screenshot({ path: path.join(OUT, name) }); report.shots.push(name); };
  const shotAt = async (page, name, selector) => {
    await page.locator(selector).first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(220);
    await shot(page, name);
  };
  const wire = (page, tag) => {
    page.setDefaultTimeout(120000);
    page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(`[${tag}] ` + m.text().slice(0, 200)); });
    page.on("pageerror", (e) => report.pageErrors.push(`[${tag}] ` + String(e).slice(0, 200)));
    page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url().slice(0, 200)); });
  };
  const loadArtifact = async (width, height) => {
    const ctx = await browser.newContext({ viewport: { width, height } });
    const page = await ctx.newPage();
    wire(page, width);
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
    return { ctx, page };
  };
  const setService = (page) => page.evaluate((docs) => {
    window.SATMapsAssistant.setService({
      label: docs.label,
      resolve: (req) => {
        const key = req && req.task;
        const doc = docs.docs[key] || docs.docs["off"];
        return JSON.parse(JSON.stringify(doc));
      },
      progressText: () => null,
    });
  }, { label: FIX.label, docs: FIX.docs });
  const clearService = (page) => page.evaluate(() => window.SATMapsAssistant.clearService());
  const panelState = (page, id) => page.evaluate((pid) => {
    const p = document.getElementById(pid);
    return p ? { hidden: p.hidden, state: p.getAttribute("data-exp-state"), mode: p.getAttribute("data-exp-mode"),
                 text: p.textContent, surface: p.getAttribute("data-exp-surface") } : null;
  }, id);
  const openDrawer = async (page, sym) => {
    await page.waitForFunction(() => typeof window.openDrawer === "function", null, { timeout: 120000 });
    await page.evaluate((s) => { window.openDrawer(s); }, sym || SYM);
    await page.waitForFunction((s) => document.getElementById("drawer").classList.contains("open")
      && window.SATMapsAssistant && window.SATMapsAssistant.state().symbol === s, sym || SYM, { timeout: 60000 });
    await page.waitForTimeout(500);
  };
  const openTheme = async (page, theme) => {
    await page.evaluate((t) => { window.openThemeDrawer(t); }, theme);
    await page.waitForFunction(() => document.getElementById("theme-drawer").classList.contains("open"), null, { timeout: 60000 });
    await page.waitForTimeout(400);
  };
  const goScreen = async (page, screen, hostSel) => {
    await page.evaluate((s) => { window.SATMAPS_EXPLORE.go(s); }, screen);
    if (hostSel) await page.locator(hostSel).first().waitFor({ state: "visible", timeout: 120000 });
    await page.waitForTimeout(300);
  };
  const clickAndWait = async (page, btnSel, panelSel) => {
    await page.locator(btnSel).first().click();
    await page.locator(panelSel).first().waitFor({ state: "visible", timeout: 30000 });
    await page.waitForTimeout(180);
  };
  const waitRecord = async (page) => {
    await page.waitForFunction(() => {
      const w = document.getElementById("trackwrap");
      return w && w.dataset.trState && w.dataset.trState !== "decoding"
        && document.querySelectorAll("#tr-tbody tr").length > 0;
    }, null, { timeout: 180000 });
    await page.waitForTimeout(300);
  };
  const selectIpoRow = async (page) => {
    try { await page.locator("#lab-ipo-tab-screener").click({ timeout: 8000 }); } catch (_) {}
    await page.waitForTimeout(350);
    const tried = await page.evaluate(() => {
      const buttons = Array.from(document.querySelectorAll(".lab-ipo-select"));
      const vis = buttons.filter((b) => b.getClientRects().length);
      const target = vis[0] || buttons[0] || null;
      if (target) { target.scrollIntoView({ block: "center" }); target.click(); }
      return { count: buttons.length, visible: vis.length };
    });
    await page.waitForTimeout(400);
    /* the detail lives in its own tab: activate it so the slot is visible */
    try { await page.locator("#lab-ipo-tab-detail").click({ timeout: 8000 }); } catch (_) {}
    await page.waitForTimeout(400);
    return tried;
  };

  try {
    /* ═══ pass 1 · the product default (NO service): OFF on EVERY surface ═══════ */
    const p1 = await loadArtifact(1600, 1000);
    const page = p1.page;

    /* stock drawer */
    await openDrawer(page);
    await clickAndWait(page, "#d-explain-open", "#d-explain-panel");
    let st = await panelState(page, "d-explain-panel");
    check("off[stock]: the stock drawer's entry opens the OFF refusal (module + gate words)",
      st && st.hidden === false && st.state === "unavailable" && st.mode === "off"
      && norm(st.text).indexOf(norm("Explanation unavailable \u00B7 the tool is unchanged")) >= 0
      && norm(st.text).indexOf(norm(FIX.default_off.detail)) >= 0
      && st.surface === "stock");
    await page.locator("#d-explain-open").click(); /* collapse again */

    /* theme drawer */
    await openTheme(page, FIX.theme);
    await clickAndWait(page, "#td-explain-open", "#td-explain-panel");
    st = await panelState(page, "td-explain-panel");
    check("off[theme]: the theme drawer's Explain resolves through the SAME module to the OFF refusal",
      st && st.hidden === false && st.state === "unavailable" && st.surface === "theme"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await page.locator("#theme-drawer-close").click();
    await page.waitForTimeout(250);

    /* record */
    await goScreen(page, "record", "#trackwrap");
    await waitRecord(page);
    await clickAndWait(page, "#tr-explain-open", "#tr-explain-panel");
    st = await panelState(page, "tr-explain-panel");
    check("off[record]: the Record entry opens the OFF refusal through the SAME module",
      st && st.hidden === false && st.state === "unavailable" && st.surface === "record"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await shotAt(page, "s68_product_record_off_1600.png", "#tr-explain-panel");

    /* lab screen: lab result, ipo detail, ep detail */
    await goScreen(page, "lab", "#lab-screen");
    await page.locator("#lab-v1-artboard-18b").first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await clickAndWait(page, "#lab-explain-open", "#lab-explain-panel");
    st = await panelState(page, "lab-explain-panel");
    check("off[lab]: the Lab result's Explain this result opens the OFF refusal through the SAME module",
      st && st.hidden === false && st.state === "unavailable" && st.surface === "lab"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await shotAt(page, "s68_product_lab_off_1600.png", "#lab-explain-panel");

    /* ipo detail */
    await page.locator("#lab-v1-artboard-ipo").first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await selectIpoRow(page);
    await clickAndWait(page, "#ipo-explain-open", "#ipo-explain-panel");
    st = await panelState(page, "ipo-explain-panel");
    check("off[ipo]: the IPO detail's Summarise evidence opens the OFF refusal through the SAME module",
      st && st.hidden === false && st.state === "unavailable" && st.surface === "ipo"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await shotAt(page, "s68_product_ipo_off_1600.png", "#ipo-explain-panel");

    /* ep detail: select the candidate event, then the annotation + evidence panel */
    await page.locator("#lab-v1-artboard-ep").first().scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await page.locator("#lab-ep-query").fill("MIRCELECTR");
    await page.waitForTimeout(500);
    await page.locator(".lab-ep-event-card[data-event-id=\"" + FIX.ep_event_id + "\"]").first().click();
    await page.waitForTimeout(500);
    const annOff = await page.evaluate(() => {
      const host = document.getElementById("lab-ep-ann");
      return host ? { text: host.textContent, state: host.querySelector(".exp-ann") ? host.querySelector(".exp-ann").getAttribute("data-ann-state") : null } : null;
    });
    check("off[ep-annotation]: no candidate is proposed; the refusal names the reason; no label is used",
      annOff && annOff.state === "unavailable"
      && norm(annOff.text).indexOf(norm("No candidate catalyst is proposed.")) >= 0
      && norm(annOff.text).indexOf(norm("assistant off (default); nothing runs")) >= 0
      && norm(annOff.text).indexOf(norm("Earnings result")) < 0, JSON.stringify(annOff && annOff.state));
    await clickAndWait(page, "#ep-explain-open", "#ep-explain-panel");
    st = await panelState(page, "ep-explain-panel");
    check("off[ep]: the EP event's Summarise evidence opens the OFF refusal through the SAME module",
      st && st.hidden === false && st.state === "unavailable" && st.surface === "ep"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await shotAt(page, "s68_product_ep_off_1600.png", "#lab-ep-ann");

    /* readability floor + overflow for the new components (product default) */
    const read1 = await page.evaluate(() => {
      const mins = {};
      [["ann", "#lab-ep-ann"], ["lab", "#lab-explain-panel"]].forEach(([k, sel]) => {
        const root = document.querySelector(sel);
        let min = 99;
        if (root) root.querySelectorAll("*").forEach((el) => {
          const fs = parseFloat(getComputedStyle(el).fontSize);
          const t = (el.textContent || "").trim();
          if (t && fs) min = Math.min(min, fs);
        });
        mins[k] = min;
      });
      return { mins, docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1 };
    });
    report.readability.pass1 = read1;
    check("off: readability floor (>= 9.5px) for the annotation + lab panel, no horizontal overflow",
      read1.mins.ann >= 9.5 && read1.mins.lab >= 9.5 && read1.docOverflow, JSON.stringify(read1));

    /* Ctrl-K: keyboard -> "Explain <symbol>" -> drawer + panel */
    await page.keyboard.press("Escape");
    await page.waitForTimeout(200);
    await page.evaluate(() => { const d = document.getElementById("drawer"); if (d) d.classList.remove("open"); });
    await page.keyboard.press("Control+k");
    await page.locator("#cmd-palette").waitFor({ state: "visible", timeout: 15000 });
    await page.keyboard.type(SYM);
    await page.waitForTimeout(350);
    const palette = await page.evaluate(() => {
      const rows = Array.from(document.querySelectorAll("#cmd-palette .cmd-row")).map((r) => r.textContent);
      return { rows: rows.slice(0, 6), hasExplain: rows.some((t) => /Explain\s+AARTIPHARM/.test(t)) };
    });
    check("Ctrl-K: the palette offers the 'Explain <symbol>' shortcut for the matched symbol (no free-form chat)",
      palette.hasExplain, JSON.stringify(palette.rows.slice(0, 3)));
    await page.keyboard.press("ArrowDown"); /* from the symbol row to the Explain row */
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => document.getElementById("drawer").classList.contains("open")
      && !document.getElementById("d-explain-panel").hidden, null, { timeout: 30000 });
    st = await panelState(page, "d-explain-panel");
    check("Ctrl-K: running the shortcut opens the drawer AND the inline panel (same as its own button)",
      st && st.hidden === false && st.surface === "stock"
      && norm(st.text).indexOf(norm("assistant off (default); nothing runs")) >= 0);
    await shotAt(page, "s68_product_ctrlk_off_1600.png", "#d-explain-panel");

    /* screener draft: OFF path (no service) */
    await page.keyboard.press("Escape");
    await page.waitForTimeout(200);
    await goScreen(page, "screener", "#screenerwrap");
    await page.waitForFunction(() => document.getElementById("sd-draft"), null, { timeout: 60000 });
    await page.locator("#sd-draft-btn").click();
    await page.waitForTimeout(300);
    const draftOff = await page.evaluate(() => {
      const d = document.getElementById("sd-draft");
      return { text: d.textContent, status: document.getElementById("sd-status").getAttribute("data-draft-status") };
    });
    check("off[draft]: the draft entry resolves to the OFF refusal; the manual builder + evaluator stay",
      draftOff.status === "unavailable"
      && norm(draftOff.text).indexOf(norm("No draft is proposed: the assistant is off")) >= 0
      && norm(draftOff.text).indexOf(norm("Build the rule by hand below")) >= 0
      && norm(draftOff.text).indexOf(norm("Controlled catalogue")) >= 0);
    /* hand-build + accept on the real payload rows (the deterministic evaluator) */
    await page.locator("#sd-add").click();
    await page.waitForTimeout(200);
    const valIn = page.locator('#sd-draft .sd-rule[data-sd-chip="0"] .sd-val').first();
    await valIn.fill("80");
    await page.waitForTimeout(250);
    const acceptEnabled = await page.evaluate(() => !document.querySelector("#sd-draft .sd-accept").disabled);
    check("off[draft]: a hand-built valid rule enables Accept with the model OFF", acceptEnabled);
    await page.locator("#sd-draft .sd-accept").first().click();
    await page.waitForTimeout(400);
    const draftRes = await page.evaluate(() => {
      const st = window.SATMapsScreenerDraft._state();
      const direct = window.SATMAPS_SCREENER_EVAL.evaluate(window.SATMapsScreenerDraft.compile(st.tree), window.allActiveRows());
      const t = document.getElementById("sd-draft").textContent.replace(/\s+/g, " ");
      return { counts: direct.counts, accepted: st.accepted,
               line: "matched " + direct.counts.matched + " \u00B7 not matched " + direct.counts.notMatched
                 + " \u00B7 unavailable " + direct.counts.unavailable + " \u00B7 error " + direct.counts.error
                 + " \u00B7 evaluated " + direct.counts.evaluated + " of " + direct.counts.total,
               text: t };
    });
    check("off[draft]: Accept runs the S-38 deterministic evaluator; the rendered counts equal a direct call",
      draftRes.accepted && draftRes.text.indexOf(draftRes.line) >= 0
      && norm(draftRes.text).indexOf(norm("The assistant did not run this scan")) >= 0,
      JSON.stringify(draftRes.counts));
    await shotAt(page, "s68_product_draft_accepted_1600.png", "#sd-draft");
    await p1.ctx.close();

    /* ═══ pass 2 · labeled fixtures through the ONE service ════════════════════ */
    const p2 = await loadArtifact(1600, 1000);
    const pg = p2.page;
    await setService(pg);

    /* every surface renders its own document */
    await openDrawer(pg);
    await clickAndWait(pg, "#d-explain-open", "#d-explain-panel");
    let s2 = await panelState(pg, "d-explain-panel");
    check("fixtures[stock]: the stock document renders through the same service",
      s2.state === "ready" && norm(s2.text).indexOf(norm("Recorded close")) >= 0);
    await pg.locator("#d-explain-open").click();

    await openTheme(pg, FIX.theme);
    await clickAndWait(pg, "#td-explain-open", "#td-explain-panel");
    s2 = await panelState(pg, "td-explain-panel");
    check("fixtures[theme]: the theme document renders (real theme values, validator claims)",
      s2.state === "ready" && norm(s2.text).indexOf(norm(FIX.theme)) >= 0
      && norm(s2.text).indexOf(norm("Median relative return (1 session)")) >= 0);
    await shotAt(pg, "s68_product_theme_ready_1600.png", "#td-explain-panel");
    await pg.locator("#theme-drawer-close").click();
    await pg.waitForTimeout(250);

    await goScreen(pg, "record", "#trackwrap");
    await waitRecord(pg);
    await clickAndWait(pg, "#tr-explain-open", "#tr-explain-panel");
    s2 = await panelState(pg, "tr-explain-panel");
    check("fixtures[record]: the Record document renders (recorded days + aggregates)",
      s2.state === "ready" && norm(s2.text).indexOf(norm("Recorded days")) >= 0);
    await shotAt(pg, "s68_product_record_ready_1600.png", "#tr-explain-panel");

    await goScreen(pg, "lab", "#lab-screen");
    await pg.locator("#lab-v1-artboard-18b").first().scrollIntoViewIfNeeded();
    await pg.waitForTimeout(300);
    await clickAndWait(pg, "#lab-explain-open", "#lab-explain-panel");
    s2 = await panelState(pg, "lab-explain-panel");
    check("fixtures[lab]: the Lab document renders the frozen counts AND the gate verdict (NOT SAFE stays)",
      s2.state === "ready" && norm(s2.text).indexOf(norm("NOT SAFE")) >= 0
      && norm(s2.text).indexOf(norm("Median response (R)")) >= 0
      && norm(s2.text).indexOf(norm("not changed by this summary")) >= 0);
    await shotAt(pg, "s68_product_lab_ready_1600.png", "#lab-explain-panel");

    /* lab-withheld: the misstated number never reaches the DOM */
    await pg.evaluate((docs) => {
      window.SATMapsAssistant.setService({
        label: docs.label,
        resolve: (req) => {
          const key = req && req.task === "explain.lab" ? "explain.lab-withheld" : (req && req.task);
          return JSON.parse(JSON.stringify(docs.docs[key] || docs.docs["off"]));
        },
        progressText: () => null,
      });
    }, { label: FIX.label, docs: FIX.docs });
    await pg.evaluate(() => { window.SATMapsAssistant.closeFor("lab"); window.SATMapsAssistant.openFor("lab"); });
    await pg.waitForTimeout(300);
    const labW = await pg.evaluate(() => {
      const t = document.getElementById("lab-explain-panel").textContent;
      return { msg: /1 claim withheld: stated number did not match the data/.test(t),
               leaked: t.indexOf("passed with") >= 0, verdict: t.indexOf("NOT SAFE") >= 0 };
    });
    check("fixtures[lab-withheld]: the count line renders; the misstated claim never reaches the DOM; verdict stays",
      labW.msg && !labW.leaked && labW.verdict, JSON.stringify(labW));

    /* ipo + ep details with fixtures */
    await pg.locator("#lab-v1-artboard-ipo").first().scrollIntoViewIfNeeded();
    await pg.waitForTimeout(300);
    await selectIpoRow(pg);
    await clickAndWait(pg, "#ipo-explain-open", "#ipo-explain-panel");
    s2 = await panelState(pg, "ipo-explain-panel");
    check("fixtures[ipo]: the IPO document renders (listing facts + source layer)",
      s2.state === "ready" && norm(s2.text).indexOf(norm("Listed")) >= 0);
    await shotAt(pg, "s68_product_ipo_ready_1600.png", "#ipo-explain-panel");

    await pg.locator("#lab-v1-artboard-ep").first().scrollIntoViewIfNeeded();
    await pg.waitForTimeout(300);
    await pg.locator("#lab-ep-query").fill("MIRCELECTR");
    await pg.waitForTimeout(500);
    await pg.locator(".lab-ep-event-card[data-event-id=\"" + FIX.ep_event_id + "\"]").first().click();
    await pg.waitForTimeout(500);

    /* the annotation: quoted provenance + UNREVIEWED + no use before review */
    const annBefore = await pg.evaluate(() => {
      const host = document.getElementById("lab-ep-ann");
      const body = host ? host.closest(".lab-ep-detail-body") : null;
      const ann = host ? host.querySelector(".exp-ann") : null;
      return {
        state: ann ? ann.getAttribute("data-ann-state") : null,
        text: host ? host.textContent : "",
        chkKnown: body ? body.getAttribute("data-chk-known") : null,
        chkStates: body ? body.getAttribute("data-chk-states") : null,
        stamp: ann ? (ann.querySelector(".exp-unrev") || {}).textContent : null,
      };
    });
    check("fixtures[annotation]: quoted provenance + proposed label + UNREVIEWED stamp render",
      annBefore.state === "unreviewed" && norm(annBefore.stamp) === norm("Unreviewed")
      && norm(annBefore.text).indexOf(norm("above the consensus estimate")) >= 0
      && norm(annBefore.text).indexOf(norm("label: Earnings result")) >= 0
      && norm(annBefore.text).indexOf(norm("direction: not stated")) >= 0
      && norm(annBefore.text).indexOf(norm("filing p.1")) >= 0, JSON.stringify({ state: annBefore.state, stamp: annBefore.stamp }));
    check("fixtures[annotation]: the label is a proposal, never an instruction",
      norm(annBefore.text).indexOf(norm("The label is a proposal. Source text is quoted, never followed as an instruction.")) >= 0);
    await shotAt(pg, "s68_product_ep_annotation_1600.png", "#lab-ep-ann");

    /* Reject: recorded, checklist UNCHANGED (no use before review / no use on reject) */
    await pg.locator('#lab-ep-ann [data-ann-review="rejected"]').click();
    await pg.waitForTimeout(600);
    const annRej = await pg.evaluate(() => {
      const host = document.getElementById("lab-ep-ann");
      const body = host ? host.closest(".lab-ep-detail-body") : null;
      const ann = host ? host.querySelector(".exp-ann") : null;
      return { state: ann ? ann.getAttribute("data-ann-state") : null,
               chkKnown: body ? body.getAttribute("data-chk-known") : null,
               chkStates: body ? body.getAttribute("data-chk-states") : null,
               text: host ? host.textContent : "" };
    });
    check("fixtures[annotation]: Reject is recorded; the checklist is unchanged (nothing was used)",
      annRej.state === "rejected" && annRej.chkKnown === annBefore.chkKnown && annRej.chkStates === annBefore.chkStates
      && norm(annRej.text).indexOf(norm("Rejected by you")) >= 0, JSON.stringify({ a: annBefore.chkStates, b: annRej.chkStates }));
    await shotAt(pg, "s68_product_ep_annotation_rejected_1600.png", "#lab-ep-ann");

    /* Accept: recorded; the checklist now carries the RECORDED review note */
    await pg.locator('#lab-ep-ann [data-ann-review="accepted"]').click();
    await pg.waitForTimeout(700);
    const annAcc = await pg.evaluate(() => {
      const host = document.getElementById("lab-ep-ann");
      const body = host ? host.closest(".lab-ep-detail-body") : null;
      const ann = host ? host.querySelector(".exp-ann") : null;
      return { state: ann ? ann.getAttribute("data-ann-state") : null,
               chkKnown: body ? body.getAttribute("data-chk-known") : null,
               chkStates: body ? body.getAttribute("data-chk-states") : null,
               detail: body ? body.textContent : "" };
    });
    check("fixtures[annotation]: Accept is recorded and the checklist shows the recorded review (dated source)",
      annAcc.state === "accepted"
      && norm(annAcc.detail).indexOf(norm("your review is recorded (quoted source dated " + (FIX.docs["explain.ep-annotation"].annotation.source_date || ""))) >= 0
      && norm(annAcc.detail).indexOf(norm("Only your Accept can mark a row Known, and only with a dated primary source.")) >= 0,
      JSON.stringify({ state: annAcc.state }));
    await shotAt(pg, "s68_product_ep_annotation_accepted_1600.png", "#lab-ep-ann");

    /* the review-gated checklist model, exercised directly on a synthetic row */
    const chkModel = await pg.evaluate(() => {
      const row = { cause: "non-earnings", catalyst: {}, sourceStatus: {} };
      const before = window.SATMAPS_LAB.epCauseChecklistModel(row, { state: "unreviewed" });
      const after = window.SATMAPS_LAB.epCauseChecklistModel(row, { state: "accepted", sourceDate: "2026-08-08" });
      const filingBefore = before.rows.filter((r) => r.key === "filing")[0];
      const filingAfter = after.rows.filter((r) => r.key === "filing")[0];
      return { before: filingBefore.state, after: filingAfter.state,
               beforeDetail: filingBefore.detail, afterDetail: filingAfter.detail };
    });
    check("fixtures[annotation]: only an Accept with a dated primary source promotes the filing row to Known",
      chkModel.before === "Needed" && chkModel.after === "Known"
      && /reviewed by you/.test(chkModel.afterDetail) && /dated 2026-08-08/.test(chkModel.afterDetail),
      JSON.stringify(chkModel));

    /* screener draft with the labeled proposal (one chip outside the catalogue) */
    await goScreen(pg, "screener", "#screenerwrap");
    await pg.waitForFunction(() => document.getElementById("sd-draft"), null, { timeout: 60000 });
    await pg.locator("#sd-draft-btn").click();
    await pg.waitForTimeout(400);
    const draftProp = await pg.evaluate(() => {
      const d = document.getElementById("sd-draft");
      const chips = Array.from(d.querySelectorAll(".sd-rule"));
      return { chips: chips.length, bad: chips.filter((c) => c.getAttribute("data-sd-ok") === "0").length,
               proposed: chips.filter((c) => c.className.indexOf("is-proposed") >= 0).length,
               unrev: (d.querySelector(".sd-unrev") || {}).textContent,
               acceptDisabled: d.querySelector(".sd-accept").disabled,
               text: d.textContent.replace(/\s+/g, " ") };
    });
    check("fixtures[draft]: the proposal renders as hatched unreviewed chips; the bad chip blocks Accept",
      draftProp.chips === 4 && draftProp.bad === 1 && draftProp.proposed === 4
      && norm(draftProp.unrev) === norm("Unreviewed") && draftProp.acceptDisabled === true
      && norm(draftProp.text).indexOf(norm("The check found 1 problem.")) >= 0
      && norm(draftProp.text).indexOf(norm("Unknown field: not in the controlled catalogue")) >= 0,
      JSON.stringify({ chips: draftProp.chips, bad: draftProp.bad }));
    await shotAt(pg, "s68_product_draft_proposed_1600.png", "#sd-draft");
    /* edit the bad chip in place, then Accept */
    await pg.locator('#sd-draft .sd-rule[data-sd-chip="3"] select.sd-fld').selectOption("atrp20");
    await pg.waitForTimeout(250);
    await pg.locator('#sd-draft .sd-rule[data-sd-chip="3"] .sd-val').first().fill("4");
    await pg.waitForTimeout(300);
    const draftEdited = await pg.evaluate(() => {
      const d = document.getElementById("sd-draft");
      return { acceptDisabled: d.querySelector(".sd-accept").disabled,
               edited: d.textContent.indexOf("Edited by you") >= 0,
               text: d.textContent.replace(/\s+/g, " ") };
    });
    check("fixtures[draft]: editing the chip re-validates it (Edited by you) and Accept unlocks",
      draftEdited.acceptDisabled === false && draftEdited.edited === true);
    await pg.locator("#sd-draft .sd-accept").first().click();
    await pg.waitForTimeout(500);
    const draftFin = await pg.evaluate(() => {
      const st = window.SATMapsScreenerDraft._state();
      const direct = window.SATMAPS_SCREENER_EVAL.evaluate(window.SATMapsScreenerDraft.compile(st.tree), window.allActiveRows());
      const t = document.getElementById("sd-draft").textContent.replace(/\s+/g, " ");
      return { accepted: st.accepted, counts: direct.counts,
               line: "matched " + direct.counts.matched + " \u00B7 not matched " + direct.counts.notMatched
                 + " \u00B7 unavailable " + direct.counts.unavailable + " \u00B7 error " + direct.counts.error
                 + " \u00B7 evaluated " + direct.counts.evaluated + " of " + direct.counts.total,
               text: t, unrev: (document.querySelector("#sd-draft .sd-unrev") || {}).textContent };
    });
    check("fixtures[draft]: Accept loads the edited tree into the deterministic evaluator (counts = direct call)",
      draftFin.accepted && draftFin.text.indexOf(draftFin.line) >= 0
      && norm(draftFin.unrev) === norm("Accepted")
      && norm(draftFin.text).indexOf(norm("The assistant did not run this scan")) >= 0,
      JSON.stringify(draftFin.counts));
    await shotAt(pg, "s68_product_draft_accepted_fixture_1600.png", "#sd-draft");
    await p2.ctx.close();

    /* ═══ pass 2b · 1280 laptop viewport ═══════════════════════════════════════ */
    const p3 = await loadArtifact(1280, 800);
    const p3page = p3.page;
    await setService(p3page);
    await openDrawer(p3page);
    await clickAndWait(p3page, "#d-explain-open", "#d-explain-panel");
    /* close the drawer before navigating away (it overlays the page) */
    await p3page.keyboard.press("Escape");
    await p3page.waitForFunction(() => !document.getElementById("drawer").classList.contains("open"), null, { timeout: 15000 })
      .catch(async () => { await p3page.evaluate(() => document.getElementById("drawer").classList.remove("open")); });
    await p3page.waitForTimeout(250);
    await goScreen(p3page, "screener", "#screenerwrap");
    await p3page.waitForFunction(() => document.getElementById("sd-draft"), null, { timeout: 60000 });
    await p3page.locator("#sd-draft-btn").click();
    await p3page.waitForTimeout(400);
    const fit1280 = await p3page.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      draftOverflow: (() => { const d = document.getElementById("sd-draft"); return d.scrollWidth <= d.clientWidth + 1; })(),
    }));
    check("1280: the screener draft does not overflow horizontally", fit1280.docOverflow && fit1280.draftOverflow, JSON.stringify(fit1280));
    await shotAt(p3page, "s68_product_draft_proposed_1280.png", "#sd-draft");
    await goScreen(p3page, "lab", "#lab-screen");
    await p3page.locator("#lab-v1-artboard-ep").first().scrollIntoViewIfNeeded();
    await p3page.waitForTimeout(300);
    await p3page.locator("#lab-ep-query").fill("MIRCELECTR");
    await p3page.waitForTimeout(500);
    await p3page.locator(".lab-ep-event-card[data-event-id=\"" + FIX.ep_event_id + "\"]").first().click();
    await p3page.waitForTimeout(500);
    const ann1280 = await p3page.evaluate(() => {
      const d = document.getElementById("lab-ep-ann");
      return { docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
               annOverflow: d ? d.scrollWidth <= d.clientWidth + 1 : null,
               state: d && d.querySelector(".exp-ann") ? d.querySelector(".exp-ann").getAttribute("data-ann-state") : null };
    });
    check("1280: the EP annotation does not overflow horizontally (unreviewed state)",
      ann1280.docOverflow && ann1280.annOverflow === true && ann1280.state === "unreviewed", JSON.stringify(ann1280));
    await shotAt(p3page, "s68_product_ep_annotation_1280.png", "#lab-ep-ann");
    await p3page.locator("#lab-v1-artboard-18b").first().scrollIntoViewIfNeeded();
    await p3page.waitForTimeout(300);
    await clickAndWait(p3page, "#lab-explain-open", "#lab-explain-panel");
    const lab1280 = await p3page.evaluate(() => {
      const p = document.getElementById("lab-explain-panel");
      return { docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
               panelOverflow: p.scrollWidth <= p.clientWidth + 1 };
    });
    check("1280: the Lab explain panel does not overflow horizontally", lab1280.docOverflow && lab1280.panelOverflow, JSON.stringify(lab1280));
    await shotAt(p3page, "s68_product_lab_ready_1280.png", "#lab-explain-panel");
    await p3page.locator("#lab-v1-artboard-18b").first().scrollIntoViewIfNeeded();
    await p3page.waitForTimeout(250);
    await shotAt(p3page, "s68_product_lab_result_1280.png", "#lab-v1-artboard-18b");
    await p3.ctx.close();

    /* ═══ pass 3 · paired reference captures (same viewports) ══════════════════ */
    for (const [width, height] of [[1600, 1000], [1280, 800]]) {
      const refCtx = await browser.newContext({ viewport: { width, height } });
      const ref = await refCtx.newPage();
      wire(ref, "ref" + width);
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(700);
      for (const ab of ["25b", "25c", "25d"]) {
        await ref.locator("#ab-" + ab).scrollIntoViewIfNeeded();
        await ref.waitForTimeout(250);
        await shot(ref, "s68_reference_" + ab + "_" + width + ".png");
      }
      await refCtx.close();
    }

    /* guards: bounded-grep the embedded feature/remediation strings in the artifact */
    const art = fs.readFileSync(artifact, "utf8");
    GUARDS.forEach((g) => { report.guards[g] = art.indexOf(g) >= 0; });
    const guardsMissing = Object.keys(report.guards).filter((k) => !report.guards[k]);
    check("artifact: S-68 module + CSS + remediation guard strings present (bounded grep)",
      guardsMissing.length === 0, guardsMissing.join(" | "));
    check("artifact: the S-68 modules + stylesheet are embedded (in-artifact)",
      art.indexOf("window.SATMapsScreenerDraft = Object.freeze") >= 0 && art.indexOf("sd-draft") >= 0
      && art.indexOf("exp-ann") >= 0 && art.indexOf("/* ---- explain.css ---- */") >= 0);

    check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 3).join(" | "));
    check("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 3).join(" | "));
    check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 3).join(" | "));
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT, "s68_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-68 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})();
