/* Owner visible-text inventory (playwright) — reads EVERY visible string per route.
 * For each route: full visible-text dump with style metadata (font-size/family/color),
 * deduped with counts, plus a true-viewport screenshot at 1600x1000.
 * Output: <outdir>/<route>.txt + <route>_1600.png + _summary.txt (font histograms).
 * CLI: <node> tools/owner_text_inventory.cjs <artifact.html> [outdir] [routes-csv]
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
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
const artifact = process.argv[2] || path.join(REPO, "market_map_2026-10-01.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/owner_visual_20261004/routes");
fs.mkdirSync(OUT, { recursive: true });
const only = process.argv[4] ? process.argv[4].split(",") : null;

const EXTRACT = () => {
  const out = { lines: [], fonts: {}, sizes: {}, capped: false };
  const seen = new Map();
  const walk = (el) => {
    for (const c of el.childNodes) {
      if (c.nodeType === 1) {
        const t = c.tagName;
        if (t === "SCRIPT" || t === "STYLE" || t === "NOSCRIPT" || t === "SVG" || t === "PATH") continue;
        const cs = getComputedStyle(c);
        if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity) === 0) continue;
        const inOpenDialog = c.closest && c.closest("dialog[open]");
        if (c.offsetParent === null && cs.position !== "fixed" && !inOpenDialog) continue;
        if (!inOpenDialog) {
          const r = c.getBoundingClientRect();
          if (r.width < 1 || r.height < 1) continue;
        }
        walk(c);
      } else if (c.nodeType === 3) {
        const raw = (c.textContent || "").replace(/\s+/g, " ").trim();
        if (!raw || raw.length < 2) continue;
        const p = c.parentElement; if (!p) continue;
        const cs = getComputedStyle(p);
        const text = raw.length > 260 ? raw.slice(0, 260) + " …[+" + (raw.length - 260) + "]" : raw;
        const fs = cs.fontSize, fam = cs.fontFamily.split(",")[0].replace(/['"]/g, "").trim();
        const key = text + "|" + fs + "|" + fam + "|" + cs.color;
        if (seen.has(key)) { seen.get(key).n++; continue; }
        const hint = p.id ? "#" + p.id : (p.className && typeof p.className === "string" ? "." + p.className.split(/\s+/).slice(0, 2).join(".") : p.tagName.toLowerCase());
        seen.set(key, { n: 1, text, fs, fam, color: cs.color, hint, tag: p.tagName.toLowerCase() });
        out.fonts[fam] = (out.fonts[fam] || 0) + 1;
        out.sizes[fs] = (out.sizes[fs] || 0) + 1;
      }
    }
  };
  walk(document.body);
  const rows = [...seen.values()].sort((a, b) => parseFloat(a.fs) - parseFloat(b.fs));
  if (rows.length > 2400) { out.capped = rows.length; }
  out.lines = rows.slice(0, 2400).map((r) => `[${r.fs} ${r.fam} ${r.color} ×${r.n}] (${r.tag}${r.hint}) ${r.text}`);
  return out;
};

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const consoleErrors = [];
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text().slice(0, 160)); });
  page.on("pageerror", (e) => consoleErrors.push("PAGEERROR " + String(e).slice(0, 160)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 540000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 300000 });

  const summary = [];
  const capture = async (name) => {
    if (only && !only.includes(name)) return;
    await page.waitForTimeout(1100);
    const data = await page.evaluate(EXTRACT);
    fs.writeFileSync(path.join(OUT, name + ".txt"),
      `# route: ${name}\n# artifact: ${path.basename(artifact)}\n# unique visible strings: ${data.lines.length}${data.capped ? " (capped from " + data.capped + ")" : ""}\n\n` + data.lines.join("\n") + "\n");
    await page.screenshot({ path: path.join(OUT, name + "_1600.png") });
    const fam = Object.entries(data.fonts).sort((a, b) => b[1] - a[1]).map(([k, v]) => k + "×" + v).join("  ");
    const sz = Object.entries(data.sizes).sort((a, b) => parseFloat(a[0]) - parseFloat(b[0])).map(([k, v]) => k + "×" + v).join("  ");
    summary.push(`## ${name}\n  strings: ${data.lines.length}${data.capped ? " (capped " + data.capped + ")" : ""}\n  families: ${fam}\n  sizes: ${sz}`);
    console.log(name, "->", data.lines.length, "strings");
  };

  // 1) TODAY (default)
  await capture("today");
  // 2) drawer on first card
  if (!only || only.includes("drawer")) {
    await page.evaluate(() => { const c = document.querySelector("#cards-map-slot .card"); if (c) c.click(); });
    await capture("drawer");
    await page.evaluate(() => { const c = document.getElementById("drawerclose"); if (c) c.click(); });
    await page.waitForTimeout(400);
  }
  // 3) explore screens
  const screens = ["market", "breadth", "setups", "record", "themes", "flow", "rrg", "matrix", "health", "lab", "screener"];
  for (const s of screens) {
    await page.evaluate((sc) => { window.SATMAPS_EXPLORE.go(sc); }, s);
    await capture("screen_" + s);
  }
  // 4) settings tabs
  await page.evaluate(() => { window.SATMAPS_EXPLORE.goToday(); });
  await page.waitForTimeout(600);
  if (!only || only.includes("settings_display") || only.includes("settings_gates") || only.includes("settings_info") || only.includes("settings_services")) {
    await page.evaluate(() => { const b = document.getElementById("btn-open-settings"); if (b) b.click(); });
    await capture("settings_display");
    for (const [tab, name] of [["gates", "settings_gates"], ["info", "settings_info"], ["services", "settings_services"]]) {
      await page.evaluate((t) => { if (typeof switchSettingsTab === "function") switchSettingsTab(t); }, tab);
      await capture(name);
    }
  }
  fs.writeFileSync(path.join(OUT, "_summary.txt"), "# font/size summary per route\n\n" + summary.join("\n\n") + "\n\n# console errors (" + consoleErrors.length + "):\n" + consoleErrors.slice(0, 30).join("\n") + "\n");
  console.log("DONE. routes written:", summary.length, "| console errors:", consoleErrors.length);
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(1); });
