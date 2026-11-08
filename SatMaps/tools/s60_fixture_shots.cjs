"use strict";
/* S-60 fixture screenshots — renders EVERY fixture state of the shared "Data needed"
 * component (ui/js/needed.js) in a real browser at true viewport sizes, plus one
 * keyboard-focus state, and asserts the in-browser DOM (segments, counts, stamps,
 * no-zero, no focusables inside the graphic).
 * The fixture page is written to views/audit/s60/ and is labeled DESIGN FIXTURE —
 * NOT PRODUCT DATA; nothing here becomes product data.
 * Usage: node tools/s60_fixture_shots.cjs
 * Attribution-ID: attr-satmaps-s60-data-needed-graphic-20261004-sub01
 */
const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const OUT = path.join(REPO, "views", "audit", "s60");
fs.mkdirSync(OUT, { recursive: true });

const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const SPECS = JSON.parse(fs.readFileSync(path.join(__dirname, "s60_fixture_specs.json"), "utf8"));
const NEEDED_JS = fs.readFileSync(path.join(REPO, "ui/js/needed.js"), "utf8");
const SCREENER_JS = fs.readFileSync(path.join(REPO, "ui/js/screener.js"), "utf8");
const NEEDED_CSS = fs.readFileSync(path.join(REPO, "ui/css/newsprint_needed.css"), "utf8");

const page_html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>S-60 Data needed — design fixtures</title>
<style>
:root{--newsprint:#F4F1EA;--paper:#FFFDF7;--ink:#121212;--ink-muted:#6B6558;--blue:#1F3BFF;--up:#007A50;--down:#C8102E;--warn:#955300;--hover:#E8E3D8;--font-ui:"Space Grotesk","Public Sans",system-ui,sans-serif;--font-mono:"IBM Plex Mono",ui-monospace,monospace}
body{background:var(--newsprint);color:var(--ink);font-family:var(--font-ui);margin:0;padding:18px 22px 60px}
.fixture-banner{border:3px solid var(--ink);background:var(--paper);padding:10px 14px;margin-bottom:18px;font:700 13px var(--font-mono);text-transform:uppercase;letter-spacing:.05em}
.fixture-banner small{display:block;font:12px var(--font-ui);text-transform:none;letter-spacing:0;color:var(--ink-muted);margin-top:4px}
.fixture-case{margin:0 0 30px;padding:12px 14px 16px;border:1px solid var(--ink-muted);background:var(--paper);max-width:860px}
.fixture-case h2{margin:0 0 2px;font:700 13px var(--font-mono)}
.fixture-case .fixture-label{font:11px var(--font-mono);color:var(--ink-muted);text-transform:uppercase;margin:0 0 12px}
.fixture-case .fixture-stmt{font:12px var(--font-ui);border:1px dashed var(--ink);padding:8px 10px;background:var(--newsprint)}
.fixture-focus-row{margin-top:10px}
.fixture-focus-row button{font:700 12px var(--font-mono);padding:6px 10px;border:2px solid var(--ink);background:var(--paper);color:var(--ink);cursor:pointer}
.sm-stamp{display:inline-block;font-family:var(--font-mono);font-size:11px;padding:2px 7px;border:1px solid var(--ink);text-transform:uppercase;line-height:1.2}
.sm-stamp--dashed{border-style:dashed}
${NEEDED_CSS}
</style></head>
<body>
<div class="fixture-banner">DESIGN FIXTURE — NOT PRODUCT DATA<small>S-60 shared Data needed graphic · fixture values only · node S-60, 2026-10-04</small></div>
<div id="cases"></div>
<div class="fixture-focus-row"><button id="fixture-focus-target" type="button">fixture control after the graphic (keyboard focus check)</button></div>
<script id="fixture-data" type="application/json">${JSON.stringify(SPECS).replace(/<\//g, "<\\/")}</script>
<script>${NEEDED_JS}</script>
<script>${SCREENER_JS}</script>
<script>
"use strict";
var D = JSON.parse(document.getElementById("fixture-data").textContent);
var N = window.SATMapsNeeded;
function stmt(text) { var p = document.createElement("p"); p.className = "fixture-stmt"; p.textContent = text; return p; }
var host = document.getElementById("cases");
D.cases.forEach(function (c) {
  var box = document.createElement("section");
  box.className = "fixture-case"; box.id = "case-" + c.id;
  var h = document.createElement("h2"); h.textContent = c.id; box.appendChild(h);
  var lab = document.createElement("p"); lab.className = "fixture-label";
  lab.textContent = "design fixture — not product data · " + c.title; box.appendChild(lab);
  var mount = document.createElement("div"); mount.className = "fixture-mount"; box.appendChild(mount);
  host.appendChild(box);
  if (c.kind === "render") {
    var n = N.dataNeeded(c.spec); box.dataset.nullOk = String(!!n); if (n) mount.appendChild(n);
  } else if (c.kind === "screener-preset") {
    var spec = N.screenerSpec(window.SATMAPS_SCREENER.PRESETS[0]);
    var n2 = spec ? N.dataNeeded(spec) : null; box.dataset.nullOk = String(!!n2); if (n2) mount.appendChild(n2);
  } else if (c.kind === "stale-source") {
    var spec2 = N.staleSourceSpec(c.src);
    var n3 = spec2 ? N.dataNeeded(spec2) : null; box.dataset.nullOk = String(!!n3); if (n3) mount.appendChild(n3);
  } else if (c.kind === "null-expect") {
    var isNull = N.dataNeeded({ title: "T", inputs: c.inputs, footer: "NOT EVALUATED" }) === null;
    box.dataset.nullOk = String(isNull);
    mount.appendChild(stmt("Data needed graphic: NOT rendered — " + c.expect.nullReason +
      " (resolveState: " + N.resolveState({ required: c.inputs }) + ")"));
  } else if (c.kind === "gate-fail") {
    var isNull2 = N.dataNeeded({ title: "T", inputs: c.required, footer: "NOT EVALUATED" }) === null;
    box.dataset.nullOk = String(isNull2);
    mount.appendChild(stmt("Data needed graphic: NOT rendered — " + c.expect.nullReason +
      ". resolveState: " + N.resolveState({ required: c.required, gateFailed: true }) + "."));
    mount.appendChild(stmt("Measured gate (fixture): " + c.measurement.label + " " + c.measurement.value +
      " vs requirement " + c.measurement.requirement + " — the close-location bar shows the measurement; this is not missing evidence."));
  } else if (c.kind === "screener-admitted") {
    var admittedPreset = { name: "Quant", status: "admitted", dataThrough: "fixture-session", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02" };
    box.dataset.nullOk = String(N.screenerSpec(admittedPreset) === null);
    var hostDiv = document.createElement("div");
    mount.appendChild(hostDiv);
    window.SATMAPS_SCREENER.mount(hostDiv, { result: {
      status: "admitted", session: "fixture-session",
      preset: { id: "quant-chartink-v1", name: "Quant", version: "1.0", source: "https://chartink.com/screener/quant", sourceChecked: "2026-10-02" },
      universe: { kind: "Futures", memberCount: 1 },
      freshness: { class: "unverified", note: "labeled fixture" },
      scan: { gate: "labeled fixture", requested: 1, withCandles: 1, candlesFetched: 26 },
      counts: { matched: 1, notMatched: 0, unavailable: 0, error: 0, evaluated: 1, total: 1 },
      rows: [{ symbol: "FIXTURE1", series: "FUT", state: "true", outcome: "true" }],
    } });
  }
});
</script>
</body></html>
`;
const fixturePath = path.join(OUT, "s60_needed_fixtures_20261004.html");
fs.writeFileSync(fixturePath, page_html, "utf8");

const report = { fixturePage: path.basename(fixturePath), viewport: "1600x1000", shots: [], checks: [], failures: [], consoleErrors: [], pageErrors: [] };
const check = (name, ok, detail) => { report.checks.push({ name, ok, detail: detail === undefined ? null : detail }); if (!ok) report.failures.push(name + (detail ? " :: " + detail : "")); };

const fontProbe = `(() => {
  const out = [];
  document.querySelectorAll('.fixture-case .sm-needed').forEach((root) => {
    root.querySelectorAll('*').forEach((el) => {
      if (!el.textContent || !el.textContent.trim()) return;
      if (el.children.length && el.querySelector('*')) { /* containers skipped below */ }
      const fs = parseFloat(getComputedStyle(el).fontSize);
      if (Number.isFinite(fs) && el.children.length === 0) out.push({ cls: el.className, size: fs });
    });
  });
  return out;
})()`;

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 200)));
  await page.goto("file:///" + fixturePath.replace(/\\/g, "/"));
  await page.waitForTimeout(400);

  const ids = await page.evaluate(() => [...document.querySelectorAll(".fixture-case")].map((b) => b.id));
  check("fixture page renders all cases", ids.length === SPECS.cases.length, ids.join(","));

  for (const c of SPECS.cases) {
    const sel = "#case-" + c.id;
    const state = await page.evaluate((s) => {
      const box = document.querySelector(s);
      const g = box.querySelector(".sm-needed");
      const text = box.textContent;
      const bar = g ? g.querySelectorAll(".sm-needed-seg") : [];
      const cls = (k) => [...bar].filter((x) => x.classList.contains(k)).length;
      return {
        nullOk: box.dataset.nullOk,
        hasGraphic: !!g,
        segments: bar.length, present: cls("is-present"), missing: cls("is-missing"), na: cls("is-na"),
        count: g ? (g.querySelector(".sm-needed-count") || {}).textContent || "" : "",
        footer: g ? [...g.querySelectorAll(".sm-stamp")].map((x) => x.textContent).join("|") : "",
        stamp: g ? (g.querySelector(".sm-needed-stamp") || {}).textContent || "" : "",
        focusables: g ? g.querySelectorAll("a,button,input,select,textarea,[tabindex]").length : 0,
        zero: /(^|[^0-9])0([^0-9]|$)/.test(g ? g.textContent : ""),
        dash: g ? g.textContent.indexOf("—") >= 0 : false,
        resultsShown: box.textContent.indexOf("Results — session fixture-session") >= 0,
        barCount: box.querySelectorAll(".sm-needed-bar").length,
      };
    }, sel);
    if (c.kind === "render" || c.kind === "screener-preset" || c.kind === "stale-source") {
      const e = c.expect;
      check(c.id + ": graphic rendered", state.hasGraphic && state.nullOk === "true");
      check(c.id + ": segments reconcile", state.segments === e.present + e.missing + e.na && state.present === e.present && state.missing === e.missing && state.na === e.na, JSON.stringify(state));
      check(c.id + ": count text", state.count === e.countText, state.count + " != " + e.countText);
      check(c.id + ": footer stamp", state.footer.indexOf(e.footer) >= 0, state.footer);
      check(c.id + ": ghost stamp", e.ghost ? state.stamp === "PLACEHOLDER · NO VALUES" : state.stamp === "", state.stamp);
      check(c.id + ": no zero / no dash", !state.zero && !state.dash);
      check(c.id + ": no focusables inside the graphic", state.focusables === 0, String(state.focusables));
    } else {
      check(c.id + ": null path honored in browser", state.nullOk === "true" && !state.hasGraphic, JSON.stringify(state));
      if (c.kind === "screener-admitted") check(c.id + ": admitted results rendered, no graphic", state.resultsShown);
    }
    await page.locator(sel).scrollIntoViewIfNeeded();
    await page.waitForTimeout(120);
    await page.screenshot({ path: path.join(OUT, c.shot) });
    report.shots.push(c.shot);
  }

  // keyboard focus state: Tab reaches the fixture control after the graphic; focus is visible.
  await page.locator("#case-quant-scan-not-run").scrollIntoViewIfNeeded();
  await page.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
  const tabStops = [];
  let focusState = null;
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press("Tab");
    focusState = await page.evaluate(() => {
      const el = document.activeElement;
      const cs = el ? getComputedStyle(el) : null;
      return { id: el ? el.id : null, tag: el ? el.tagName : null, outlineStyle: cs ? cs.outlineStyle : null, boxShadow: cs ? cs.boxShadow : null };
    });
    tabStops.push(focusState.id || focusState.tag);
    if (focusState.id === "fixture-focus-target") break;
  }
  report.tabStops = tabStops;
  check("keyboard: Tab reaches the control after the graphic", focusState.id === "fixture-focus-target", JSON.stringify({ tabStops, focusState }));
  check("keyboard: focus indicator present", focusState.outlineStyle !== "none" || (focusState.boxShadow && focusState.boxShadow !== "none"), JSON.stringify(focusState));
  await page.screenshot({ path: path.join(OUT, "s60_fixture_keyboard_focus_1600.png") });
  report.shots.push("s60_fixture_keyboard_focus_1600.png");

  // readability: computed font sizes + contrast for the component's text tiers.
  const sizes = await page.evaluate(fontProbe);
  const minSize = Math.min(...sizes.map((s) => s.size));
  check("readability: every component text tier >= 9.5px", sizes.length > 0 && sizes.every((s) => s.size >= 9.5), "min " + minSize);
  const contrast = await page.evaluate(() => {
    const why = document.querySelector("#case-plan-unavailable .sm-needed-list .why");
    const count = document.querySelector("#case-quant-scan-not-run .sm-needed-count");
    const lum = (rgb) => {
      const m = rgb.match(/(\d+)\D+(\d+)\D+(\d+)/);
      const f = (v) => { v = v / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      return 0.2126 * f(+m[1]) + 0.7152 * f(+m[2]) + 0.0722 * f(+m[3]);
    };
    const ratio = (a, b) => { const la = lum(a), lb = lum(b); const hi = Math.max(la, lb), lo = Math.min(la, lb); return (hi + 0.05) / (lo + 0.05); };
    const paper = getComputedStyle(document.body).getPropertyValue("--paper").trim();
    const paperRgb = "rgb(255,253,247)";
    return {
      whyColor: getComputedStyle(why).color, whyRatio: ratio(getComputedStyle(why).color, paperRgb),
      countColor: getComputedStyle(count).color, countRatio: ratio(getComputedStyle(count).color, paperRgb),
      paper,
    };
  });
  check("readability: muted 'why' tier contrast >= 4.5:1", contrast.whyRatio >= 4.5, JSON.stringify(contrast));
  check("readability: count tier contrast >= 4.5:1", contrast.countRatio >= 4.5, JSON.stringify(contrast));

  // cheap 1280 pass for two cases
  const ctx2 = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page2 = await ctx2.newPage();
  await page2.goto("file:///" + fixturePath.replace(/\\/g, "/"));
  for (const [id, shot] of [["case-quant-scan-not-run", "s60_fixture_quant_scan_not_run_1280.png"], ["case-plan-unavailable", "s60_fixture_plan_unavailable_1280.png"]]) {
    await page2.locator("#" + id).scrollIntoViewIfNeeded();
    await page2.waitForTimeout(120);
    await page2.screenshot({ path: path.join(OUT, shot) });
    report.shots.push(shot);
  }
  await browser.close();

  check("no console errors", report.consoleErrors.length === 0, report.consoleErrors.join(" | "));
  check("no page errors", report.pageErrors.length === 0, report.pageErrors.join(" | "));
  fs.writeFileSync(path.join(OUT, "s60_fixture_shots_report.json"), JSON.stringify(report, null, 2));
  console.log("S-60 fixture shots: " + report.checks.filter((c) => c.ok).length + "/" + report.checks.length + " checks PASS" +
    (report.failures.length ? " — FAILURES: " + report.failures.join(" ; ") : ""));
  console.log("shots: " + report.shots.join(", "));
  process.exit(report.failures.length ? 1 : 0);
})().catch((e) => { console.error("FATAL", e); process.exit(2); });
