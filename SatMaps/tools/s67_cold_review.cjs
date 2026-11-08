"use strict";
/* S-67 cold desktop review of the ACTUAL staged artifact, paired with the reference
 * artboard design/previews/newsprint_live_llm.html (#ab-25a assistant panel states;
 * guide §8 / screens 25a-25d).
 *
 * Passes:
 *   1. no-service pass (REAL clock, the product default): the Explain entry point in
 *      the WHY header, the OFF refusal panel (reason off, the gate's own detail), no
 *      dummy summary, keyboard entry, readability floor, no overflow, no remote calls;
 *   2. fixture passes (labeled; the s67 explain documents injected through
 *      window.SATMapsAssistant.setService): ready (four rows, hatched generated block,
 *      ticks, chips, hover cross-highlight, click-to-source, footer, View evidence),
 *      ready-quote (S1 chip -> quote), ready-withheld (count line, fabricated number
 *      never in the DOM), withheld, out-of-date (stale text never reused), quota /
 *      timeout / offline / cancelled (named refusals), over-budget (spend vs cap),
 *      generating (skeleton + cancel, stale result discarded), 1600 + 1280;
 *   3. paired reference captures of the 25a artboard at the same viewports.
 * Report + shots -> views/audit/s67/. No remote requests; no page writes.
 *
 * Usage: node tools/s67_cold_review.cjs <artifact.html> [fixtures.json]
 * Attribution-ID: attr-satmaps-s67-inline-explain-20261005-sub01
 */
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s67");
fs.mkdirSync(OUT, { recursive: true });
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");

const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s67_inline_explain_20261005_hermes_sub01.html");
const fixturesPath = process.argv[3] || path.join(REPO, "tools", "s67_explain_docs.json");
const reference = path.join(REPO, "design", "previews", "newsprint_live_llm.html");
const SYM = "AARTIPHARM";
const FIX = JSON.parse(fs.readFileSync(fixturesPath, "utf8"));
const scen = {};
FIX.scenarios.forEach((s) => { scen[s.id] = s; });
const report = {
  artifact: path.basename(artifact), artifactSha256: crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex"),
  artifactBytes: fs.statSync(artifact).size,
  fixtures: path.basename(fixturesPath), checks: [], failures: [], shots: [],
  consoleErrors: [], pageErrors: [], remoteRequests: [], readability: null, guards: {},
};
const check = (name, ok, detail) => {
  report.checks.push({ name, ok, detail: detail === undefined ? null : detail });
  if (!ok) report.failures.push(name + (detail ? " :: " + detail : ""));
  process.stdout.write((ok ? "PASS " : "FAIL ") + name + (ok || !detail ? "" : " :: " + detail) + "\n");
};
const norm = (s) => String(s || "").replace(/\s+/g, "");

/* remediation / feature guard strings that must be present in the artifact (the
   first build after the remediation pass doubles as in-artifact verification). */
const GUARDS = [
  "window.SATMapsAssistant", "exp-panel", "exp-gen", "GENERATED TEXT",
  "window.SatMapsFeedHealth", "window.SatMapsObsFacet", "window.SATMapsNeeded",
  "gate-clrange-hint", "Above 50 DMA", "TO TRIGGER",
  "The close must be at least 55% of the way from the day's low to its high",
  "No plan; no stop check is available.",
];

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
  const loadArtifact = async (width, height) => {
    const ctx = await browser.newContext({ viewport: { width, height } });
    const page = await ctx.newPage();
    wire(page, width);
    await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 240000 });
    return { ctx, page };
  };
  const openDrawer = async (page) => {
    await page.waitForFunction(() => typeof window.openDrawer === "function", null, { timeout: 120000 });
    await page.evaluate((sym) => { window.openDrawer(sym); }, SYM);
    /* the drawer must actually be open AND the module must have rendered the symbol —
       a silent early return must never let the pass continue on a closed drawer. */
    await page.waitForFunction(() => document.getElementById("drawer").classList.contains("open")
      && window.SATMapsAssistant && window.SATMapsAssistant.state().symbol === "AARTIPHARM",
      null, { timeout: 60000 });
    await page.locator("#drawer-why").waitFor({ state: "visible", timeout: 60000 });
    await page.waitForTimeout(600); /* let the drawer's own focus move (close button) settle */
  };
  const panelState = (page) => page.evaluate(() => {
    const p = document.getElementById("d-explain-panel");
    return { hidden: p.hidden, state: p.getAttribute("data-exp-state"), mode: p.getAttribute("data-exp-mode"),
             label: p.getAttribute("data-exp-label"), text: p.textContent };
  });
  const setService = (page, doc, opts) => page.evaluate((arg) => {
    const o = arg.opts || {};
    window.SATMapsAssistant.setService({
      label: arg.doc.label,
      resolve: () => (o.delayMs
        ? new Promise((res) => setTimeout(() => res(arg.doc), o.delayMs))
        : arg.doc),
      progressText: () => (o.progress || null),
    });
  }, { doc, opts: opts || {} });
  const openPanel = async (page) => {
    await page.locator("#d-explain-open").click();
    await page.locator("#d-explain-panel").waitFor({ state: "visible", timeout: 30000 });
    await page.waitForTimeout(150);
  };
  const closePanel = async (page) => {
    if (await page.locator("#d-explain-panel").isVisible()) { await page.locator("#d-explain-open").click(); await page.waitForTimeout(150); }
  };
  /* re-attempt: prefer the panel's own buttons (Try again / Refresh), fall back to
     the module API where the state carries neither. */
  const advance = async (page) => {
    const retry = page.locator("#d-explain-panel [data-exp-retry]");
    const refresh = page.locator("#d-explain-panel [data-exp-refresh]");
    if (await retry.count()) { await retry.first().click(); }
    else if (await refresh.count()) { await refresh.first().click(); }
    else { await page.evaluate(() => window.SATMapsAssistant.refresh()); }
    await page.waitForTimeout(220);
  };

  try {
    /* ═══ pass 1 · the product default (NO service): the OFF refusal ═══════════ */
    const p1 = await loadArtifact(1600, 1000);
    const page = p1.page;
    await openDrawer(page);
    const idle = await page.evaluate(() => {
      const b = document.getElementById("d-explain-open");
      const p = document.getElementById("d-explain-panel");
      return { btn: !!b, btnText: b ? b.textContent.trim() : null, expanded: b ? b.getAttribute("aria-expanded") : null,
               controls: b ? b.getAttribute("aria-controls") : null, panelHidden: p ? p.hidden : null,
               note: document.querySelector(".exp-idle-note") ? document.querySelector(".exp-idle-note").textContent : null,
               whyHasBtn: !!document.querySelector("#drawer-why #d-explain-open"),
               drawerOpen: document.getElementById("drawer").classList.contains("open"),
               moduleSymbol: window.SATMapsAssistant.state().symbol };
    });
    check("idle: the Explain entry point sits in the WHY section header, collapsed, with the optional-assistant note",
      idle.btn && idle.btnText === "Explain" && idle.expanded === "false" && idle.controls === "d-explain-panel"
      && idle.panelHidden === true && idle.whyHasBtn === true && idle.drawerOpen === true
      && idle.moduleSymbol === "AARTIPHARM"
      && /Optional assistant\. Nothing is sent until you press the button\./.test(idle.note),
      JSON.stringify(idle));

    /* keyboard entry: focus the button and press Enter (re-focus once if the
       drawer's own focus move races us) */
    await page.locator("#d-explain-open").focus();
    let focused = await page.evaluate(() => document.activeElement && document.activeElement.id);
    if (focused !== "d-explain-open") {
      await page.locator("#d-explain-open").focus();
      focused = await page.evaluate(() => document.activeElement && document.activeElement.id);
    }
    await page.keyboard.press("Enter");
    try {
      await page.locator("#d-explain-panel").waitFor({ state: "visible", timeout: 5000 });
    } catch (_) {
      await page.locator("#d-explain-open").focus();
      await page.keyboard.press("Enter");
      await page.locator("#d-explain-panel").waitFor({ state: "visible", timeout: 10000 });
    }
    const off = await panelState(page);
    check("keyboard: Enter on the focused Explain button opens the disclosure",
      focused === "d-explain-open" && off.hidden === false, JSON.stringify({ focused }));
    check("off (product default): the S-66 recorded-default refusal with the gate's own words",
      off.state === "unavailable" && off.mode === "off"
      && norm(off.text).indexOf(norm("Explanation unavailable \u00B7 the tool is unchanged")) >= 0
      && norm(off.text).indexOf(norm("Reason: the assistant is off. Nothing was shown and nothing was saved.")) >= 0
      && norm(off.text).indexOf(norm(FIX.default_off.detail)) >= 0);
    check("off: reason chips render with Off active; Try again offered; nothing sent",
      await page.evaluate(() => {
        const chips = Array.from(document.querySelectorAll("#d-explain-panel .exp-reason-chip"));
        const on = chips.filter((c) => c.className.indexOf("is-on") >= 0).map((c) => c.textContent.trim());
        return chips.length === 4 && on.length === 1 && on[0] === "Off"
          && !!document.querySelector("#d-explain-panel [data-exp-retry]")
          && document.querySelectorAll("#d-explain-panel .exp-claim, #d-explain-panel .exp-n").length === 0;
      }));
    const readOff = await page.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      let min = 99;
      p.querySelectorAll("*").forEach((el) => {
        const fs2 = parseFloat(getComputedStyle(el).fontSize);
        const t = (el.textContent || "").trim();
        if (t && fs2) min = Math.min(min, fs2);
      });
      return { min, overflow: p.scrollWidth <= p.clientWidth + 1,
               docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1 };
    });
    report.readability = readOff;
    check("off: readability floor (>= 9.5px) and no horizontal overflow in the panel",
      readOff.min >= 9.5 && readOff.overflow && readOff.docOverflow, JSON.stringify(readOff));
    await page.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await page.waitForTimeout(150);
    await shot(page, "s67_product_off_1600.png");
    await closePanel(page);
    check("toggle: clicking Explain again collapses the panel (button reports collapsed)",
      (await page.evaluate(() => document.getElementById("d-explain-panel").hidden)) === true
      && (await page.evaluate(() => document.getElementById("d-explain-open").getAttribute("aria-expanded"))) === "false");
    await p1.ctx.close();

    /* ═══ pass 2 · labeled fixture states (service injected) ═══════════════════ */
    const p2 = await loadArtifact(1600, 1000);
    const pg = p2.page;
    await openDrawer(pg);

    /* ready */
    await setService(pg, scen["ready"].doc);
    await openPanel(pg);
    const ready = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      const rows = Array.from(p.querySelectorAll("[data-exp-row]")).map((r) => r.getAttribute("data-exp-row"));
      const gen = p.querySelector(".exp-gen");
      const stamp = p.querySelector(".exp-gstamp");
      const ns = Array.from(p.querySelectorAll(".exp-n"));
      const chips = Array.from(p.querySelectorAll(".exp-ev"));
      const foot = p.querySelector(".exp-foot");
      return {
        state: p.getAttribute("data-exp-state"), rows,
        genBg: gen ? getComputedStyle(gen).backgroundImage.slice(0, 60) : null,
        genBorderLeft: gen ? getComputedStyle(gen).borderLeftStyle : null,
        stampTag: stamp ? stamp.tagName : null, stampText: stamp ? stamp.textContent : null,
        stampBg: stamp ? getComputedStyle(stamp).backgroundColor : null,
        ticks: ns.length, okTicks: ns.filter((n) => n.className.indexOf("ok") >= 0).length,
        chips: chips.map((c) => c.textContent.trim() + ":" + c.getAttribute("data-exp-cite")),
        gaps: Array.from(p.querySelectorAll(".exp-gap")).map((g) => g.textContent.trim()),
        foot: foot ? foot.textContent.replace(/\s+/g, " ").trim() : null,
        label: p.getAttribute("data-exp-label"),
        facts: p.querySelectorAll(".exp-fact").length,
      };
    });
    check("ready: four ordered rows (facts/source/generated/missing) with 8 facts, 5 ticks, 5 chips",
      ready.state === "ready" && ready.rows.join(",") === "facts,source,generated,missing"
      && ready.facts === 8 && ready.ticks === 5 && ready.okTicks === 5 && ready.chips.length === 5,
      JSON.stringify({ rows: ready.rows, facts: ready.facts, ticks: ready.ticks }));
    check("ready: the generated block is hatched with the dotted left rule and the GENERATED TEXT stamp",
      /repeating-linear-gradient/.test(ready.genBg || "") && ready.genBorderLeft === "dotted"
      && ready.stampTag === "SPAN" && /Generated text/i.test(ready.stampText || ""));
    check("ready: missing evidence renders named S-60 chips; footer carries session/hash/model/generated clock",
      ready.gaps.length === 2 && /needs: primary filing text/.test(ready.gaps[0])
      && /Based on session 2026-10-01/.test(ready.foot) && /hash [0-9a-f]{4}/.test(ready.foot)
      && /Model stub-echo-1 \(test\/replay; no model call\)/.test(ready.foot)
      && /Generated \d{2}:\d{2} UTC/.test(ready.foot));
    check("ready: the panel is visibly labeled TEST/REPLAY (no unlabeled simulation)",
      /TEST\/REPLAY/.test(ready.label) && (await pg.evaluate(() => document.getElementById("d-explain-panel").textContent.indexOf("TEST/REPLAY") >= 0)));
    /* hover + click cross-highlight + scroll */
    const chip4 = pg.locator('#d-explain-panel .exp-ev[data-exp-cite="F4"]');
    await chip4.hover();
    await pg.waitForTimeout(120);
    const hoverOn = await pg.evaluate(() => document.querySelector('#d-explain-panel .exp-fact[data-exp-ev="F4"]').className.indexOf("is-xhl") >= 0);
    await chip4.click();
    await pg.waitForTimeout(150);
    const clickOn = await pg.evaluate(() => document.querySelector('#d-explain-panel .exp-fact[data-exp-ev="F4"]').className.indexOf("is-xhl") >= 0);
    check("ready: hovering a chip cross-highlights its fact row; clicking keeps it highlighted (scroll-to-source)",
      hoverOn && clickOn, JSON.stringify({ hoverOn, clickOn }));
    /* view evidence */
    await pg.locator("#d-explain-panel [data-exp-view]").click();
    await pg.waitForTimeout(120);
    const evOpen = await pg.evaluate(() => {
      const d = document.querySelector("#d-explain-panel .exp-evidence");
      return { open: d.open, text: d.textContent.indexOf("Pack hash") >= 0 && d.textContent.indexOf("F1") >= 0 };
    });
    check("ready: View evidence expands the pack details (hashes + internal handles live in details only)",
      evOpen.open && evOpen.text, JSON.stringify(evOpen));
    await pg.locator("#d-explain-panel .exp-evidence").evaluate((n) => { n.open = false; n.hidden = true; });
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_ready_1600.png");
    await pg.locator("#d-explain-panel .exp-foot").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_ready_lower_1600.png");

    /* ready-quote: S1 chip resolves to the quote */
    await setService(pg, scen["ready-quote"].doc);
    await advance(pg);
    const s1 = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      const chip = p.querySelector('.exp-ev[data-exp-cite="S1"]');
      const quote = p.querySelector('.exp-quote[data-exp-ev="S1"]');
      if (chip) chip.dispatchEvent(new MouseEvent("mouseenter", { bubbles: true }));
      return { chip: !!chip, quoteText: quote ? quote.textContent : null,
               highlighted: quote ? quote.className.indexOf("is-xhl") >= 0 : false };
    });
    check("ready-quote: the attributed quote renders and its chip highlights the quote block",
      s1.chip && /bonus issue/.test(s1.quoteText || "") && s1.highlighted, JSON.stringify({ chip: s1.chip }));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_ready_quote_1600.png");

    /* ready-withheld: count line; fabricated number never in the DOM */
    await setService(pg, scen["ready-withheld"].doc);
    await advance(pg);
    const rw = await pg.evaluate(() => {
      const t = document.getElementById("d-explain-panel").textContent;
      return { msg: /1 claim withheld: stated number did not match the data/.test(t),
               fabricated: t.indexOf("700.00") >= 0 || t.indexOf("The stop was") >= 0,
               claims: document.querySelectorAll("#d-explain-panel .exp-claim").length };
    });
    check("ready-withheld: the validator's count line renders and the fabricated number NEVER reaches the DOM",
      rw.msg && !rw.fabricated && rw.claims === 3, JSON.stringify(rw));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_withheld_line_1600.png");

    /* withheld: no generated text survives */
    await setService(pg, scen["withheld"].doc);
    await advance(pg);
    const wh = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      return { state: p.getAttribute("data-exp-state"),
               claims: p.querySelectorAll(".exp-claim").length,
               msg: /1 claim withheld: stated number did not match the data/.test(p.textContent),
               fabricated: p.textContent.indexOf("700.00") >= 0 };
    });
    check("withheld: state withheld, no generated text, count line shown, fabricated token absent",
      wh.state === "withheld" && wh.claims === 0 && wh.msg && !wh.fabricated, JSON.stringify(wh));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_withheld_1600.png");

    /* out-of-date: stale text never reused as current */
    await setService(pg, scen["out-of-date"].doc);
    await advance(pg);
    const od = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      const t = p.textContent;
      return { state: p.getAttribute("data-exp-state"), stamp: /Out of date/i.test(t),
               hashChange: /hash [0-9a-f]{4}\u2026 \u2192 [0-9a-f]{4}\u2026/.test(t),
               staleText: t.indexOf("recorded close") >= 0 || t.indexOf("968.50") >= 0,
               claims: p.querySelectorAll(".exp-claim").length };
    });
    check("out-of-date: stamped, hash change shown, old text never reused as current",
      od.state === "out_of_date" && od.stamp && od.hashChange && !od.staleText && od.claims === 0,
      JSON.stringify(od));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_out_of_date_1600.png");

    /* named refusals: quota / timeout / offline / cancelled */
    for (const [id, words] of [["quota", "the call quota is used up"], ["timeout", "the request timed out"],
                               ["offline", "the source is offline"], ["cancelled", "the call was cancelled"]]) {
      await setService(pg, scen[id].doc);
      await advance(pg);
      const u = await pg.evaluate(() => {
        const p = document.getElementById("d-explain-panel");
        const on = Array.from(p.querySelectorAll(".exp-reason-chip")).filter((c) => c.className.indexOf("is-on") >= 0).map((c) => c.textContent.trim());
        return { state: p.getAttribute("data-exp-state"), reason: p.querySelector(".exp-unav").getAttribute("data-exp-reason"),
                 text: p.textContent.replace(/\s+/g, " "), active: on, retry: !!p.querySelector("[data-exp-retry]") };
      });
      const rawCode = id.replace("quota", "quota-exceeded");
      const rawBan = rawCode.indexOf("-") >= 0 ? u.text.indexOf(rawCode) < 0 : true;
      check("unavailable[" + id + "]: named reason rendered plainly (no raw code), Try again offered",
        u.state === "unavailable" && u.reason === rawCode
        && u.text.indexOf("Reason: " + words + ".") >= 0 && rawBan && u.retry,
        JSON.stringify({ reason: u.reason, active: u.active, retry: u.retry }));
      if (id === "quota") {
        await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
        await pg.waitForTimeout(120);
        await shot(pg, "s67_product_unavailable_quota_1600.png");
      }
    }

    /* over-budget */
    await setService(pg, scen["over-budget"].doc);
    await advance(pg);
    const ob = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      const bar = p.querySelector(".exp-use");
      return { state: p.getAttribute("data-exp-state"), bar: bar ? bar.getAttribute("aria-label") : null,
               paused: /Assistant paused \u00B7 over budget/.test(p.textContent),
               spend: /spend today 1\.00 of cap 1\.00/.test(p.textContent),
               dis: !!p.querySelector("button[disabled]") };
    });
    check("over-budget: paused with the spend bar, spend vs cap and the disabled Explain",
      ob.state === "over_budget" && ob.bar === "Spend 1.00 of 1.00" && ob.paused && ob.spend && ob.dis,
      JSON.stringify(ob));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(150);
    await shot(pg, "s67_product_over_budget_1600.png");

    /* generating + cancel (delayed service), stale result discarded */
    await setService(pg, scen["ready"].doc, { delayMs: 1500, progress: FIX.generating.progress });
    await advance(pg);
    const gen = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      return { state: p.getAttribute("data-exp-state"),
               sk: p.querySelectorAll(".exp-skrow").length,
               progress: p.textContent.indexOf("1,240 tokens in") >= 0,
               cancel: !!p.querySelector("[data-exp-cancel]") };
    });
    check("generating: stepped skeleton of four rows + labeled progress + Cancel",
      gen.state === "generating" && gen.sk === 4 && gen.progress && gen.cancel, JSON.stringify(gen));
    await pg.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await pg.waitForTimeout(120);
    await shot(pg, "s67_product_generating_1600.png");
    await pg.locator("#d-explain-panel [data-exp-cancel]").click();
    await pg.waitForTimeout(150);
    const canc = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      return { state: p.getAttribute("data-exp-state"),
               reason: p.querySelector(".exp-unav") ? p.querySelector(".exp-unav").getAttribute("data-exp-reason") : null };
    });
    check("cancel: mid-flight cancellation reports the cancelled refusal", canc.state === "unavailable" && canc.reason === "cancelled", JSON.stringify(canc));
    await pg.waitForTimeout(1700); /* the delayed result arrives now */
    const stale = await pg.evaluate(() => {
      const p = document.getElementById("d-explain-panel");
      return { state: p.getAttribute("data-exp-state"), claims: p.querySelectorAll(".exp-claim").length };
    });
    check("cancel: the in-flight result arriving later is DISCARDED (never shown as current)",
      stale.state === "unavailable" && stale.claims === 0, JSON.stringify(stale));

    /* 1280 pass: ready + over-budget */
    await setService(pg, scen["ready"].doc);
    await advance(pg);
    const fit = await pg.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      panelOverflow: (() => { const p = document.getElementById("d-explain-panel"); return p.scrollWidth <= p.clientWidth + 1; })(),
    }));
    await p2.ctx.close();
    const p3 = await loadArtifact(1280, 800);
    await openDrawer(p3.page);
    await setService(p3.page, scen["ready"].doc);
    await openPanel(p3.page);
    const fit1280 = await p3.page.evaluate(() => ({
      docOverflow: document.documentElement.scrollWidth <= window.innerWidth + 1,
      panelOverflow: (() => { const p = document.getElementById("d-explain-panel"); return p.scrollWidth <= p.clientWidth + 1; })(),
    }));
    check("1280: the open panel does not overflow horizontally",
      fit.docOverflow && fit.panelOverflow && fit1280.docOverflow && fit1280.panelOverflow,
      JSON.stringify({ fit, fit1280 }));
    await p3.page.locator("#d-explain-panel").scrollIntoViewIfNeeded();
    await p3.page.waitForTimeout(150);
    await shot(p3.page, "s67_product_ready_1280.png");
    await p3.page.locator("#d-explain-open").click();
    await p3.page.waitForTimeout(120);
    await shot(p3.page, "s67_product_idle_1280.png");
    await p3.ctx.close();

    /* ═══ pass 3 · paired reference captures (same viewports) ══════════════════ */
    for (const [width, height] of [[1600, 1000], [1280, 800]]) {
      const refCtx = await browser.newContext({ viewport: { width, height } });
      const ref = await refCtx.newPage();
      wire(ref, "ref" + width);
      await ref.goto(URLF(reference), { waitUntil: "load", timeout: 120000 });
      await ref.waitForTimeout(700);
      await ref.locator("#ab-25a").scrollIntoViewIfNeeded();
      await ref.waitForTimeout(250);
      await shot(ref, "s67_reference_25a_" + width + ".png");
      if (width === 1600) {
        await ref.locator("#ab-25a .lv-drawer").first().scrollIntoViewIfNeeded();
        await ref.waitForTimeout(220);
        await shot(ref, "s67_reference_25a_drawer_1600.png");
        await ref.locator("#ab-25a .lv-states").first().scrollIntoViewIfNeeded();
        await ref.waitForTimeout(220);
        await shot(ref, "s67_reference_25a_states_1600.png");
      }
      await refCtx.close();
    }

    /* guards: bounded-grep the embedded feature/remediation strings in the artifact */
    const art = fs.readFileSync(artifact, "utf8");
    GUARDS.forEach((g) => { report.guards[g] = art.indexOf(g) >= 0; });
    const guardsMissing = Object.keys(report.guards).filter((k) => !report.guards[k]);
    check("artifact: S-67 module + CSS + remediation guard strings present (bounded grep)",
      guardsMissing.length === 0, guardsMissing);
    check("artifact: explain module + stylesheet are actually embedded (in-artifact)",
      art.indexOf("window.SATMapsAssistant = Object.freeze") >= 0 && art.indexOf("/* ---- explain.css ---- */") >= 0);

    check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.slice(0, 2).join(" | "));
    check("no page errors", report.pageErrors.length === 0, report.pageErrors.slice(0, 2).join(" | "));
    check("no remote requests", report.remoteRequests.length === 0, report.remoteRequests.slice(0, 2).join(" | "));
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT, "s67_cold_review_report.json"), JSON.stringify(report, null, 2));
  console.log("S-67 cold review: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})();
