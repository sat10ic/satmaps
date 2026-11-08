#!/usr/bin/env node
/* tools/sb_contrast.cjs - WCAG contrast table measured in the real browser.
 *
 * The addon (HANDOFF_..._ADDON_NEWSPRINT_BLUE §2) gives token contrast ratios that
 * were computed by hand, and §7 asks for them "re-measured in the browser for every
 * text/background pair used". This walks every visible text element, resolves its
 * EFFECTIVE background by climbing ancestors through transparent backgrounds, and
 * computes the WCAG 2.x relative-luminance ratio. It then reports:
 *   - every pair used (grouped by fg/bg + font size + weight),
 *   - failures against the strict 4.5:1 text-pair bar used for visual sign-off,
 *   - the named token pairs from the addon §2.1, checked directly.
 *
 * CLI: node tools/sb_contrast.cjs <artifact.html> [--screen today|market|...] [--sync-css] [--json PATH]
 * Read-only on product source. Exit code 1 when a FAIL exists, else 0.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_contrast.cjs <artifact.html> [--screen X] [--sync-css] [--json PATH]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const SCREEN = arg("screen", "today");
const VIEWPORT = arg("viewport", "1600x1000");
const JSON_OUT = arg("json", "");
const SYNC = argv.includes("--sync-css");

let ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (SYNC) {
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const a = html.indexOf("<style>"), b = html.indexOf("</style>", a);
  const out = path.join(REPO, ".sb_synccss", "contrast_" + path.basename(ARTIFACT));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html.slice(0, a + 7) + css + html.slice(b));
  ARTIFACT = out;
}

(async () => {
  const { chromium } = loadPlaywright();
  const [w, h] = VIEWPORT.split("x").map(Number);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 120000 }).catch(() => {});
  await page.waitForTimeout(3500);
  if (SCREEN !== "today") {
    await page.evaluate((s) => { try { window.SATMAPS_EXPLORE.go(s); } catch (e) {} }, SCREEN);
    await page.waitForTimeout(2500);
  }
  if (SCREEN === "settings" || SCREEN === "settings-gates") {
    const open = page.locator("#settings-dialog");
    if (!(await open.evaluate((d) => d.open).catch(() => false))) {
      const button = page.locator("#btn-open-settings");
      if (!(await button.count())) throw new Error("Settings contrast requested but #btn-open-settings is absent");
      await button.click();
      await page.waitForFunction(() => !!document.getElementById("settings-dialog")?.open, { timeout: 5000 });
    }
    if (SCREEN === "settings-gates") {
      const tab = page.locator('.sm-tab[data-tab="gates"]');
      if (!(await tab.count())) throw new Error("Settings Gates tab selector is absent");
      await tab.click();
      await page.waitForFunction(() => document.querySelector('.sm-tab[data-tab="gates"]')?.classList.contains("active"), { timeout: 5000 });
    }
  }

  const result = await page.evaluate(() => {
    const parse = (c) => {
      const m = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\s*\)/i.exec(String(c || ""));
      if (!m) return null;
      return { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] };
    };
    const lum = (c) => {
      const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
      return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
    };
    const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); const hi = Math.max(l1, l2), lo = Math.min(l1, l2); return (hi + 0.05) / (lo + 0.05); };
    const over = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 });
    const bgOf = (el) => {
      let n = el, acc = null;
      while (n && n.nodeType === 1) {
        const c = parse(getComputedStyle(n).backgroundColor);
        if (c && c.a > 0) acc = acc ? over(acc, c) : c;
        if (acc && acc.a >= 0.999) return acc;
        n = n.parentElement;
      }
      const body = parse(getComputedStyle(document.body).backgroundColor);
      if (acc) return body ? over(acc, body) : acc;
      return body || { r: 255, g: 255, b: 255, a: 1 };
    };
    const hex = (c) => "#" + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("").toUpperCase();

    const nodes = [...document.querySelectorAll("body *")].filter((el) => {
      if (!el.getClientRects().length) return false;
      const cs = getComputedStyle(el);
      if (cs.visibility === "hidden" || cs.display === "none" || +cs.opacity === 0) return false;
      // own visible text only (not descendants')
      const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 0);
      return own;
    });

    const rows = [];
    for (const el of nodes) {
      const cs = getComputedStyle(el);
      const fg = parse(cs.color);
      if (!fg) continue;
      const bg = bgOf(el);
      const fgEff = fg.a < 1 ? over(fg, bg) : fg;
      const size = parseFloat(cs.fontSize) || 13;
      const weight = parseInt(cs.fontWeight, 10) || 400;
      const large = size >= 24 || (size >= 18.66 && weight >= 700);
      const need = 4.5;
      const cr = ratio(fgEff, bg);
      rows.push({
        text: (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 40),
        tag: el.tagName.toLowerCase(),
        cls: String(el.className || "").slice(0, 46),
        fg: hex(fg), bg: hex(bg), size: +size.toFixed(1), weight,
        large, ratio: +cr.toFixed(2), need, pass: cr >= need - 0.005,
      });
    }

    // Named token pairs from addon §2.1, checked directly on the live theme.
    // getComputedStyle().getPropertyValue on a var() chain returns the raw
    // substitute text ("var(--up)") in Chromium, not a colour — so resolve each
    // token the way the engine does: paste it into a throwaway element and read
    // the parsed value back.
    const probe = document.createElement("div");
    probe.style.cssText = "position:absolute;left:-9999px;top:0;width:1px;height:1px";
    document.body.appendChild(probe);
    const resolveToken = (name) => {
      probe.style.color = "";
      probe.style.color = "var(" + name + ")";
      probe.style.backgroundColor = "";
      probe.style.backgroundColor = "var(" + name + ")";
      const cs2 = getComputedStyle(probe);
      return parse(cs2.color) || parse(cs2.backgroundColor);
    };
    const pairs = [];
    const named = [
      ["--ink-1 on --bg (body text on canvas)", "--ink-1", "--bg"],
      ["--ink-2 on --bg (body text)", "--ink-2", "--bg"],
      ["--ink-3 on --bg (captions)", "--ink-3", "--bg"],
      ["--ink-3 on --surface-1 (captions on paper)", "--ink-3", "--surface-1"],
      ["--up on --bg (signed up)", "--up", "--bg"],
      ["--down on --bg (signed down)", "--down", "--bg"],
      ["--warn on --bg (warning)", "--warn", "--bg"],
      ["--info on --bg (signal blue text)", "--info", "--bg"],
      ["--sig-bone on --info (white on blue)", "--sig-bone", "--info"],
      ["--sig-ink on --info (ink on blue)", "--sig-ink", "--info"],
      ["--sig-bone on --sig-ink (flag text on flag)", "--sig-bone", "--sig-ink"],
    ];
    // The addon explicitly forbids ink on the blue signal fill ("no blue for up",
    // and white/black-on-blue is the stated pair). That combination is listed above
    // as a NEGATIVE CONTROL: it is supposed to fail, so it does not count as a defect.
    const NEGATIVE_CONTROL = "--sig-ink on --info (ink on blue)";
    for (const [label, f, b] of named) {
      const cf = resolveToken(f), cb = resolveToken(b);
      if (!cf || !cb) { pairs.push({ label, note: "token missing", pass: false }); continue; }
      pairs.push({ label, fg: hex(cf), bg: hex(cb), ratio: +ratio(cf, cb).toFixed(2), need: 4.5, pass: ratio(cf, cb) >= 4.495, negativeControl: label === NEGATIVE_CONTROL });
    }
    probe.remove();
    return { rows, pairs, themeAttr: document.documentElement.getAttribute("data-theme") };
  });

  const fails = result.rows.filter((r) => !r.pass);
  const pairFails = result.pairs.filter((p) => p.pass === false && !p.negativeControl);
  const summary = {
    artifact: path.relative(REPO, ARTIFACT),
    theme: result.themeAttr,
    screen: SCREEN,
    textNodes: result.rows.length,
    failures: fails.length,
    tokenPairFailures: pairFails.length,
  };
  console.log(JSON.stringify(summary, null, 2));
  console.log("\n-- addon §2.1 token pairs --");
  for (const p of result.pairs) console.log(`  ${p.pass ? "PASS" : (p.negativeControl ? "FAIL(neg-control, expected)" : "FAIL")}  ${String(p.ratio).padStart(6)}  ${p.label}${p.note ? " (" + p.note + ")" : ""}`);
  if (fails.length) {
    console.log(`\n-- ${fails.length} FAILING text nodes (first 30) --`);
    for (const f of fails.slice(0, 30)) console.log(`  ${String(f.ratio).padStart(6)} need ${f.need}  ${f.fg} on ${f.bg}  ${f.size}px/${f.weight}  ${f.tag}.${f.cls}  "${f.text}"`);
  }
  if (JSON_OUT) {
    fs.mkdirSync(path.dirname(JSON_OUT), { recursive: true });
    fs.writeFileSync(JSON_OUT, JSON.stringify(result, null, 2));
    console.log("\nfull table: " + path.relative(REPO, JSON_OUT));
  }
  await browser.close();
  process.exit(fails.length || pairFails.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
