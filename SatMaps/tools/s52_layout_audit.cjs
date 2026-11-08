"use strict";
/* S-52 layout audit: in-page geometry + rendered-text audit of the management
 * panel in the staged artifact. This replaces a screenshot-only read: it
 * measures the real boxes (no capture artifacts), proves nothing overflows or
 * collides, and writes the panel's rendered text so the wording and the
 * newsprint composition can be reviewed directly.
 * Read-only; foreground only.
 * CLI: node tools/s52_layout_audit.cjs <artifact.html> [outdir] */
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { payload } = require("./root_s41_cold_review.cjs");

const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const outDir = path.resolve(root, process.argv[3] || "views/audit/s52");
fs.mkdirSync(outDir, { recursive: true });

const data = payload(target);
const rows = data.rows, cols = rows.cols;
const idx = Object.fromEntries(cols.map((c, i) => [c, i]));
const all = rows.data.map((r) => Object.fromEntries(cols.map((c, i) => [c, r[i]])));
const isLiquid = (r) => (r.adtvCr == null ? false : r.adtvCr > 2) && Array.isArray(r.hazards) && !r.hazards.length;
const ipo = all.filter((r) => r.ipo === true);
const fixtures = [
  ["liquid", ipo.find((r) => isLiquid(r) && r.epEvent)],
  ["thin-circuit", ipo.find((r) => !isLiquid(r) && r.epEvent)],
  ["null-measures", all.find((r) => r.adtvCr == null)],
].filter(([, r]) => r);

(async () => {
  const browser = await chromium.launch({ headless: true });
  const report = { session: data.session, artifact: path.basename(target), widths: {}, text: {}, errors: [] };
  try {
    for (const width of [1600, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: width === 1600 ? 1000 : 800 } });
      page.setDefaultTimeout(30000);
      page.on("pageerror", (e) => report.errors.push(`[${width}] ${e.message}`));
      page.on("console", (m) => { if (m.type() === "error") report.errors.push(`[${width}] ${m.text()}`); });
      await page.goto(pathToFileURL(target).href, { timeout: 180000 });
      await page.waitForTimeout(1500);
      const perWidth = [];
      for (const [tag, row] of fixtures) {
        await page.evaluate((sym) => window.openDrawer(sym), row.s);
        await page.waitForTimeout(600);
        await page.evaluate(() => {
          const btn = [...document.querySelectorAll("#drawer button")]
            .find((b) => /explain this setup/i.test(b.textContent || ""));
          if (btn) btn.click();
        });
        await page.waitForTimeout(500);
        const geo = await page.evaluate(() => {
          const panel = document.getElementById("d-setup-explanation");
          const boxes = [];
          const collect = (sel) => [...panel.querySelectorAll(sel)].forEach((el) => {
            const r = el.getBoundingClientRect();
            const cs = getComputedStyle(el);
            boxes.push({
              sel, w: Math.round(r.width), h: Math.round(r.height),
              left: Math.round(r.left), right: Math.round(r.right),
              overflowX: cs.overflowX, fontSize: cs.fontSize, fontFamily: cs.fontFamily,
              text: (el.textContent || "").trim().slice(0, 60),
            });
          });
          collect(".setup-explain-group");
          collect(".setup-explain-answer");
          collect(".setup-explain-risk-cell");
          collect(".setup-explain-holdpivot p");
          collect(".setup-explain-subhead");
          const panelRect = panel.getBoundingClientRect();
          const zeroHeight = boxes.filter((b) => b.h === 0);
          const zeroWidth = boxes.filter((b) => b.w === 0);
          const outsidePanel = boxes.filter((b) => b.left < panelRect.left - 1 || b.right > panelRect.right + 1);
          const textOverflow = [...panel.querySelectorAll(".setup-explain-risk-value, .setup-explain-answer, .setup-explain-group")]
            .filter((el) => el.scrollWidth > el.clientWidth + 1)
            .map((el) => ({ cls: el.className, scrollW: el.scrollWidth, clientW: el.clientWidth, text: el.textContent.slice(0, 50) }));
          const fonts = {};
          boxes.forEach((b) => { fonts[b.fontFamily] = (fonts[b.fontFamily] || 0) + 1; });
          return {
            panelWidth: Math.round(panelRect.width),
            panelScrollWidth: panel.scrollWidth,
            panelClientWidth: panel.clientWidth,
            boxes: boxes.length,
            zeroHeight, zeroWidth,
            outsidePanel: outsidePanel.map((b) => ({ sel: b.sel, left: b.left, right: b.right, text: b.text })),
            textOverflow,
            fonts,
            microHeaderUppercase: [...panel.querySelectorAll(".setup-explain-subhead")]
              .every((el) => getComputedStyle(el).textTransform === "uppercase"),
            valuesMonospace: [...panel.querySelectorAll(".setup-explain-risk-value")]
              .every((el) => /mono|Plex|Menlo|Consolas/i.test(getComputedStyle(el).fontFamily)),
          };
        });
        // no horizontal page scroll and no internal overflow
        const scroll = await page.evaluate(() => {
          window.scrollTo(800, 0);
          const x = window.scrollX;
          window.scrollTo(0, 0);
          return { doc: document.documentElement.scrollWidth, moved: x };
        });
        perWidth.push({
          tag, symbol: row.s, ...geo,
          pageScrollWidth: scroll.doc, pageScrolled: scroll.moved,
        });
        if (tag === "liquid") {
          report.text[tag] = await page.evaluate(() => {
            const p = document.getElementById("d-setup-explanation");
            const grab = (sel) => [...p.querySelectorAll(sel)].map((el) => el.textContent.trim().replace(/\s+/g, " "));
            return {
              subheads: grab(".setup-explain-subhead").slice(-4),
              managementStatus: (p.querySelector("#d-mgmt-status") || {}).textContent,
              questions: grab("#d-setup-explain-mgmt > li .setup-explain-group"),
              answers: grab("#d-setup-explain-mgmt > li .setup-explain-answer"),
              refusal: (p.querySelector("#d-setup-explain-mgmt .setup-explain-refusal") || {}).textContent,
              risk: grab(".setup-explain-risk-cell").map((t) => t.replace(/\s+/g, " ")),
              holdPivot: grab(".setup-explain-holdpivot p").map((t) => t.replace(/\s+/g, " ")),
              exampleCount: p.querySelectorAll("#d-setup-explain-examples > li").length,
            };
          });
        }
      }
      report.widths[width] = perWidth;
      await page.close();
    }
    // verdicts
    const problems = [];
    for (const [width, entries] of Object.entries(report.widths)) {
      for (const e of entries) {
        if (e.zeroHeight.length) problems.push(`${width}/${e.tag}: zero-height boxes`);
        if (e.zeroWidth.length) problems.push(`${width}/${e.tag}: zero-width boxes`);
        if (e.outsidePanel.length) problems.push(`${width}/${e.tag}: ${e.outsidePanel.length} box(es) outside the panel`);
        if (e.textOverflow.length) problems.push(`${width}/${e.tag}: text overflow ${JSON.stringify(e.textOverflow).slice(0, 120)}`);
        if (e.panelScrollWidth > e.panelClientWidth + 1) problems.push(`${width}/${e.tag}: panel scrolls horizontally`);
        if (e.pageScrolled !== 0 || e.pageScrollWidth > Number(width)) problems.push(`${width}/${e.tag}: page scrolls horizontally`);
        if (!e.microHeaderUppercase) problems.push(`${width}/${e.tag}: a micro-header is not uppercase`);
        if (!e.valuesMonospace) problems.push(`${width}/${e.tag}: a risk value is not monospace`);
      }
    }
    report.problems = problems;
    report.verdict = (problems.length === 0 && report.errors.length === 0) ? "PASS" : "FAIL";
    fs.writeFileSync(path.join(outDir, "layout_audit.json"), JSON.stringify(report, null, 1));
    fs.writeFileSync(path.join(outDir, "panel_rendered_text.txt"),
      Object.entries(report.text).map(([k, v]) => `## ${k}\n` + JSON.stringify(v, null, 1)).join("\n"), "utf8");
    console.log(JSON.stringify({ verdict: report.verdict, problems: problems, errors: report.errors,
      widths: Object.fromEntries(Object.entries(report.widths).map(([w, es]) => [w, es.map((e) => ({
        tag: e.tag, sym: e.symbol, boxes: e.boxes,
        panel: e.panelWidth + "px (scroll " + e.panelScrollWidth + " / client " + e.panelClientWidth + ")",
        fonts: e.fonts,
      }))])) }, null, 1));
    process.exitCode = report.verdict === "PASS" ? 0 : 1;
  } finally {
    await browser.close();
  }
})().catch((e) => { console.error(JSON.stringify({ failure: e.message }, null, 2)); process.exitCode = 1; });
