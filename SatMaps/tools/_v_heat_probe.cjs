#!/usr/bin/env node
/* tools/_v_heat_probe.cjs — scratch (V lane): how long does the pulse strip's heat
 * item cost per render? Measures renderPulseStrip() and a full render() on the
 * cards view against the temp preview. Not part of the Gate V package.
 *   node tools/_v_heat_probe.cjs < /dev/null
 */
"use strict";
const path = require("path");
const os = require("os");
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

(async () => {
  const preview = path.join(os.tmpdir(), "satmaps_v_preview_main.html");
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto("file:///" + preview.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(2500);
  const out = await page.evaluate(() => {
    const t = (fn, n) => { const a = performance.now(); for (let i = 0; i < (n || 1); i++) fn(); return Math.round((performance.now() - a) / (n || 1) * 100) / 100; };
    const res = {};
    renderPulseStrip();
    res.heat_cached_ms = t(() => pulseHeatCached(), 20);
    res.pulse_model_ms = t(() => pulseModel(), 20);
    res.pulse_html_ms = t(() => pulseItemsHtml(pulseModel()), 20);
    res.pulse_strip_ms = t(() => renderPulseStrip(), 20);
    res.pa_buckets_ms = t(() => paBuckets(allActiveRows()), 5);
    res.full_render_ms = t(() => render(), 5);
    return res;
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(String(e && e.stack ? e.stack : e)); process.exit(2); });
