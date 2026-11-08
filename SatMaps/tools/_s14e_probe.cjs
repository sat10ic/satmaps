/* S-14e probe — read-only. CLI: node tools/_s14e_probe.cjs <artifact.html> <outdir>
 * Measures the signal-theme stat/pulse strip: strip geometry, per-item box + visual
 * order of .pulse-k (label) / .pulse-v (value), computed type, and the #pulse-data
 * surveillance chip treatment. Screenshots the strip element only. Result: check.json
 */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const FILE = path.resolve(process.argv[2] || "market_map_preview_signal.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14e/before");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });
  page.on("pageerror", (e) => errs.push("PAGEERR " + String(e.message).slice(0, 300)));
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForTimeout(4500);

  const out = { artifact: FILE, theme: null, strip: null, items: [], dataCell: null, consoleErrors: errs };

  out.theme = await page.evaluate(() => document.documentElement.getAttribute("data-theme"));
  out.strip = await page.evaluate(() => {
    const s = document.querySelector(".satmaps-stat-slot .pulse-strip");
    if (!s) return { err: "no strip" };
    const b = s.getBoundingClientRect();
    const cs = getComputedStyle(s);
    return {
      rect: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) },
      display: cs.display, columns: cs.gridTemplateColumns, height: cs.height,
      bg: cs.backgroundColor, borderBottom: cs.borderBottomWidth + " " + cs.borderBottomColor,
    };
  });
  out.items = await page.evaluate(() => {
    const rows = [];
    for (const it of document.querySelectorAll(".satmaps-stat-slot .pulse-item")) {
      const b = it.getBoundingClientRect();
      const cs = getComputedStyle(it);
      const k = it.querySelector(".pulse-k"), v = it.querySelector(".pulse-v");
      const kb = k && k.getBoundingClientRect(), vb = v && v.getBoundingClientRect();
      const kcs = k && getComputedStyle(k), vcs = v && getComputedStyle(v);
      rows.push({
        id: it.id, rect: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) },
        flexDir: cs.flexDirection, pad: cs.padding, bg: cs.backgroundColor,
        borderRight: cs.borderRightWidth + " " + cs.borderRightColor,
        k: k ? { text: k.textContent.trim(), y: Math.round(kb.y), h: Math.round(kb.height), fs: kcs.fontSize, fw: kcs.fontWeight, color: kcs.color, ff: kcs.fontFamily.split(",")[0] } : null,
        v: v ? { text: v.textContent.trim(), y: Math.round(vb.y), h: Math.round(vb.height), fs: vcs.fontSize, fw: vcs.fontWeight, color: vcs.color, ff: vcs.fontFamily.split(",")[0] } : null,
        valueAboveLabel: (vb && kb) ? (vb.y < kb.y) : null,
      });
    }
    return rows;
  });
  out.dataCell = await page.evaluate(() => {
    const it = document.getElementById("pulse-data");
    if (!it) return { err: "no #pulse-data" };
    const chip = it.querySelector(".pulse-stale");
    const b = it.getBoundingClientRect();
    const cb = chip && chip.getBoundingClientRect();
    const ccs = chip && getComputedStyle(chip);
    return {
      rect: { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height) },
      bg: getComputedStyle(it).backgroundColor,
      html: it.innerHTML.replace(/\s+/g, " ").slice(0, 400),
      chip: chip ? { text: chip.textContent.trim(), rect: { x: Math.round(cb.x), y: Math.round(cb.y), w: Math.round(cb.width), h: Math.round(cb.height) },
        fs: ccs.fontSize, fw: ccs.fontWeight, color: ccs.color, bg: ccs.backgroundColor, border: ccs.borderWidth + " " + ccs.borderColor, radius: ccs.borderRadius } : null,
    };
  });

  const el = await page.$(".satmaps-stat-slot .pulse-strip");
  if (el) await el.screenshot({ path: path.join(OUT, "strip.png") });
  out.extra = await page.evaluate(() => {
    const chip = document.getElementById("satmaps-session-chip");
    const reg = document.getElementById("pulse-regime");
    const dot = reg && reg.querySelector(".pulse-dot");
    const sub = reg && reg.querySelector(".pulse-sub");
    const net = document.getElementById("pulse-net");
    const netV = net && net.querySelector(".pulse-v");
    const spark = document.querySelector("#pulse-above50 .pulse-spark");
    const dotS = dot && getComputedStyle(dot), subS = sub && getComputedStyle(sub), netS = netV && getComputedStyle(netV);
    return {
      sessionChip: chip ? { text: chip.textContent.trim(), explain: chip.getAttribute("data-explain"), title: (chip.getAttribute("title") || "").slice(0, 80) } : null,
      regimeCell: reg ? { k: reg.querySelector(".pulse-k").textContent.trim(), v: reg.querySelector(".pulse-v").innerText.replace(/\s+/g, " ").trim(),
        dot: dot ? { w: dotS.width, h: dotS.height, radius: dotS.borderRadius, bg: dotS.backgroundColor } : null,
        sub: sub ? { text: sub.textContent.trim(), fs: subS.fontSize, color: subS.color } : null } : null,
      netCell: netV ? { text: netV.innerText.replace(/\s+/g, " ").trim(), cls: netV.className, color: netS.color } : null,
      spark: spark ? { w: spark.getAttribute("width"), h: spark.getAttribute("height"), cols: spark.querySelectorAll(".pulse-spark-col").length } : null,
    };
  });
  await page.screenshot({ path: path.join(OUT, "today.png") });
  fs.writeFileSync(path.join(OUT, "check.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1).slice(0, 9000));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
