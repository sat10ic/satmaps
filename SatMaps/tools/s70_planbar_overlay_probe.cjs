/*
 * S-70 / V70-03 PAINT OVERLAY probe.
 *
 * The plan-bar rects measure correct: fill rgb(200,16,46) / rgb(0,122,80),
 * fill-opacity 1, display inline, visibility visible, non-zero on-screen boxes at
 * y=464 and y=668.  Yet the rendered pixels inside those boxes are paper
 * (255,253,247) plus a muted hatch (107,101,88).  So something is painted OVER
 * the svg.  getComputedStyle on an element never reports its ::before/::after
 * content box, and never reports a sibling/overlay stacked above it — which is
 * exactly how a DOM probe passes while the paint fails (DEC-092).
 *
 * This probe answers: what element is actually on top at the centre of each
 * plan-bar segment, what are the ::before/::after content boxes + backgrounds of
 * every ancestor, and does any ancestor or overlay carry a hatch gradient or a
 * solid background that would hide the fill.
 *
 * CLI: <node> tools/s70_planbar_overlay_probe.cjs <artifact.html> [outdir]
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

const artifact = process.argv[2];
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/s70/overlayprobe");
const FIX = JSON.parse(fs.readFileSync(path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = [];
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });

  const d = FIX.ready;
  await page.evaluate((doc) => {
    window.__SATMAPS_S69_PACK__ = doc.pack || null;
    window.__SATMAPS_S69_REPORT__ = doc.report || null;
    window.__SATMAPS_BUILD_HASH__ = doc.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = doc.override || null;
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach((n) => n.parentNode && n.parentNode.removeChild(n));
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, d);
  await page.waitForTimeout(400);
  await page.evaluate(() => { const b = document.getElementById("btn-open-briefing"); if (b) b.click(); });
  await page.waitForTimeout(700);

  const out = await page.evaluate(() => {
    const desc = (n) => n ? (n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") +
      (n.getAttribute && n.getAttribute("class") ? "." + String(n.getAttribute("class")).trim().split(/\s+/).join(".") : "")) : "null";
    const pseudo = (el, which) => {
      const cs = getComputedStyle(el, which);
      if (!cs) return null;
      const content = cs.content;
      const bb = el.getBoundingClientRect();
      return {
        content,
        display: cs.display, position: cs.position, zIndex: cs.zIndex,
        background: cs.backgroundImage === "none" ? cs.backgroundColor : (cs.backgroundImage || "").slice(0, 200),
        backgroundColor: cs.backgroundColor,
        backgroundImage: cs.backgroundImage === "none" ? "" : cs.backgroundImage.slice(0, 200),
        opacity: cs.opacity, mixBlendMode: cs.mixBlendMode,
        inset: { top: cs.top, right: cs.right, bottom: cs.bottom, left: cs.left },
        w: +bb.width.toFixed(1), h: +bb.height.toFixed(1), x: +bb.x.toFixed(1), y: +bb.y.toFixed(1),
        hasBox: (cs.content !== "none" && cs.content !== "normal") || cs.backgroundImage !== "none",
      };
    };
    const stack = (el) => {
      const out = [];
      let n = el;
      while (n && n !== document.documentElement && out.length < 22) {
        const cs = getComputedStyle(n);
        out.push({
          el: desc(n),
          position: cs.position, zIndex: cs.zIndex,
          backgroundColor: cs.backgroundColor,
          backgroundImage: cs.backgroundImage === "none" ? "" : cs.backgroundImage.slice(0, 160),
          opacity: cs.opacity, mixBlendMode: cs.mixBlendMode,
          overflow: cs.overflow, isolation: cs.isolation, filter: cs.filter,
          bb: (() => { const b = n.getBoundingClientRect(); return { x: +b.x.toFixed(1), y: +b.y.toFixed(1), w: +b.width.toFixed(1), h: +b.height.toFixed(1) }; })(),
          before: pseudo(n, "::before"),
          after: pseudo(n, "::after"),
        });
        n = n.parentElement;
      }
      return out;
    };
    const probes = [];
    document.querySelectorAll(".an-pb-risk, .an-pb-reward").forEach((r, i) => {
      const bb = r.getBoundingClientRect();
      const cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2;
      const hit = document.elementFromPoint(cx, cy);
      const hits = document.elementsFromPoint(cx, cy).map(desc);
      probes.push({
        i, cls: r.getAttribute("class"),
        center: { x: +cx.toFixed(1), y: +cy.toFixed(1) },
        topHit: desc(hit),
        stack: hits.slice(0, 8),
        stackHasSelf: hits.indexOf(desc(r)) >= 0,
      });
    });
    return {
      probes,
      firstStack: stack(document.querySelector(".an-planbar-svg")),
      sheetStack: stack(document.getElementById("analyst-sheet")),
      hatchRules: (() => {
        /* which loaded stylesheet rules mention a repeating gradient AND could
           reach the plan bar?  Collect class names that carry one. */
        const names = new Set();
        for (const ss of Array.from(document.styleSheets)) {
          let rules;
          try { rules = ss.cssRules; } catch (_) { continue; }
          for (const r of Array.from(rules || [])) {
            if (!r.selectorText || !r.style) continue;
            const bi = r.style.backgroundImage || "";
            if (bi.indexOf("repeating-linear-gradient") >= 0) {
              (r.selectorText.match(/\.[A-Za-z0-9_-]+/g) || []).forEach((n) => names.add(n));
            }
          }
        }
        return Array.from(names).sort();
      })(),
    };
  });

  await page.screenshot({ path: path.join(OUT, "s70_overlay_probe_1600.png") });
  fs.writeFileSync(path.join(OUT, "s70_overlay_probe_report.json"), JSON.stringify({ artifact, at: new Date().toISOString(), out, consoleErrors: errs }, null, 2));
  await browser.close();
  console.log(JSON.stringify({ probes: out.probes, hatchRules: out.hatchRules, consoleErrors: errs }, null, 2));
})();
