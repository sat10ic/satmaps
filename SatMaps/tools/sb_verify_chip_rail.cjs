/* Cold-load verify chip overflow + Plans ruler containment + collapsible tonight rail.
 * CLI: node tools/sb_verify_chip_rail.cjs <artifact.html>
 * Read-only on product source. Writes shots under views/audit/_map_probe/chip_overflow_fix/
 * Attribution-ID: attr-satmaps-chip-rail-20260928-001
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
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const FILE = process.argv.slice(2).find((a) => !a.startsWith("--"));
if (!FILE) {
  console.error("usage: node tools/sb_verify_chip_rail.cjs <artifact.html>");
  process.exit(2);
}
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such artifact: " + ART); process.exit(2); }

const OUTDIR = path.join(REPO, "views", "audit", "_map_probe", "chip_overflow_fix");
fs.mkdirSync(OUTDIR, { recursive: true });

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 300)); });

  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 240000 }).catch(() => {});
  await page.waitForTimeout(5000);

  // Clear any prior rail preference so default expanded is measurable
  await page.evaluate(() => {
    try { localStorage.removeItem("satmaps.todayRailCollapsed"); } catch (e) {}
  });
  // Re-apply expanded via toggle helper if present
  await page.evaluate(() => {
    const layout = document.getElementById("today-hero-layout");
    if (layout) layout.classList.remove("rail-collapsed");
    const btn = document.getElementById("today-rail-toggle");
    if (btn) {
      btn.setAttribute("aria-expanded", "true");
      btn.textContent = "Hide session \u25B8";
    }
  });
  await page.waitForTimeout(300);

  const measure = await page.evaluate(() => {
    const layout = document.getElementById("today-hero-layout");
    const rail = document.getElementById("today-rail");
    const btn = document.getElementById("today-rail-toggle");
    const cardsHero = document.getElementById("cards-hero");
    const cards = document.querySelector("#cards-map-slot .cards");

    // Chip zone outlines must not use outline (outside box)
    const zChips = [...document.querySelectorAll("#cards-map-slot .chip.z-coil, #cards-map-slot .chip.z-os, #cards-map-slot .chip.z-ext")];
    const chipChecks = zChips.slice(0, 40).map((ch) => {
      const cs = getComputedStyle(ch);
      const card = ch.closest(".card");
      const cr = card ? card.getBoundingClientRect() : null;
      const r = ch.getBoundingClientRect();
      const spill = cr ? {
        left: Math.round((r.left - cr.left) * 10) / 10,
        right: Math.round((cr.right - r.right) * 10) / 10,
        top: Math.round((r.top - cr.top) * 10) / 10,
        bottom: Math.round((cr.bottom - r.bottom) * 10) / 10,
      } : null;
      // Neighbor outline collision proxy: distance between chip rects in same card
      return {
        cls: ch.className,
        outline: cs.outlineStyle + " " + cs.outlineWidth,
        outlineOffset: cs.outlineOffset,
        border: cs.borderTopWidth + " " + cs.borderTopStyle + " " + cs.borderTopColor,
        boxSizing: cs.boxSizing,
        overflow: cs.overflow,
        spill,
        insideCard: spill ? (spill.left >= -0.5 && spill.right >= -0.5 && spill.top >= -0.5 && spill.bottom >= -0.5) : null,
      };
    });

    // Neighbor gap between consecutive chips in first card with z-coil
    let minGap = null;
    const firstCard = document.querySelector("#cards-map-slot .card");
    if (firstCard) {
      const chips = [...firstCard.querySelectorAll(".chip")];
      for (let i = 0; i < chips.length - 1; i++) {
        const a = chips[i].getBoundingClientRect();
        const b = chips[i + 1].getBoundingClientRect();
        if (Math.abs(a.top - b.top) < 4) {
          const gap = b.left - a.right;
          if (minGap === null || gap < minGap) minGap = Math.round(gap * 10) / 10;
        }
      }
    }

    // Plans tonight rulers
    const rulers = [...document.querySelectorAll(".p-ruler-host")];
    const rulerChecks = rulers.slice(0, 12).map((host) => {
      const hr = host.getBoundingClientRect();
      // climb to a bordered plan card if present
      let card = host.closest(".p-row, .plan-row, .today-p, [class*='plan']") || host.parentElement;
      const cardR = card ? card.getBoundingClientRect() : hr;
      const labels = [...host.querySelectorAll(".sig-ruler-seg-label, .sig-ruler-below-label, .sig-ruler-close")];
      const spills = labels.map((lab) => {
        const r = lab.getBoundingClientRect();
        return {
          text: (lab.textContent || "").trim().slice(0, 40),
          leftPastHost: Math.round((hr.left - r.left) * 10) / 10,
          rightPastHost: Math.round((r.right - hr.right) * 10) / 10,
          leftPastCard: Math.round((cardR.left - r.left) * 10) / 10,
        };
      });
      return {
        labelCount: labels.length,
        hostOverflowX: getComputedStyle(host).overflowX,
        worstLeftPastHost: Math.max(0, ...spills.map((s) => s.leftPastHost)),
        worstLeftPastCard: Math.max(0, ...spills.map((s) => s.leftPastCard)),
        spills: spills.filter((s) => s.leftPastHost > 1 || s.leftPastCard > 1 || s.rightPastHost > 1).slice(0, 4),
      };
    });

    const fontSizes = [...document.querySelectorAll("#cards-map-slot .chip, #today-rail, .today-rail-toggle, .p-ruler-host .sig-ruler-seg-label")]
      .slice(0, 80)
      .map((el) => parseFloat(getComputedStyle(el).fontSize))
      .filter((n) => isFinite(n));
    const minFont = fontSizes.length ? Math.min(...fontSizes) : null;

    return {
      theme: document.documentElement.getAttribute("data-theme"),
      railTogglePresent: !!btn,
      railCollapsed: !!(layout && layout.classList.contains("rail-collapsed")),
      railWidth: rail ? Math.round(rail.getBoundingClientRect().width) : null,
      cardsHeroWidth: cardsHero ? Math.round(cardsHero.getBoundingClientRect().width) : null,
      cardCols: cards ? getComputedStyle(cards).gridTemplateColumns.split(" ").length : null,
      cardCount: document.querySelectorAll("#cards-map-slot .card").length,
      zChipCount: zChips.length,
      chipChecksSample: chipChecks.slice(0, 8),
      chipsOutsideCard: chipChecks.filter((c) => c.insideCard === false).length,
      chipsStillOutline: chipChecks.filter((c) => c.outline && !/^none\b/i.test(c.outline.split(" ")[0]) && c.outline.split(" ")[0] !== "none").length,
      minNeighborGap: minGap,
      rulerHostCount: rulers.length,
      rulerChecks,
      rulersSpilling: rulerChecks.filter((r) => r.worstLeftPastHost > 1 || r.worstLeftPastCard > 1).length,
      minFont,
    };
  });

  // Shot A: theme chips (first card with z-coil)
  const coilCard = await page.$("#cards-map-slot .card:has(.chip.z-coil)");
  if (coilCard) {
    await coilCard.screenshot({ path: path.join(OUTDIR, "chips_zcoil_no_outline_spill.png") });
  } else {
    const anyCard = await page.$("#cards-map-slot .card");
    if (anyCard) await anyCard.screenshot({ path: path.join(OUTDIR, "chips_zcoil_no_outline_spill.png") });
  }

  // Shot B: plans ruler — scroll plans into view in rail
  await page.evaluate(() => {
    const host = document.querySelector(".p-ruler-host");
    if (host) host.scrollIntoView({ block: "center" });
  });
  await page.waitForTimeout(400);
  const planShot = await page.evaluate(() => {
    const host = document.querySelector(".p-ruler-host");
    if (!host) return null;
    let box = host.closest(".p-row") || host.parentElement || host;
    // widen to include a few plan rows
    const section = host.closest("#today") || host;
    const r = (box || section).getBoundingClientRect();
    return {
      x: Math.max(0, Math.floor(r.left) - 4),
      y: Math.max(0, Math.floor(r.top) - 8),
      width: Math.min(440, Math.ceil(r.width) + 8),
      height: Math.min(520, Math.ceil(r.height) + 16),
    };
  });
  if (planShot && planShot.width > 20) {
    await page.screenshot({ path: path.join(OUTDIR, "plans_ruler_labels_inside.png"), clip: planShot });
  } else {
    const rail = await page.$("#today-rail");
    if (rail) await rail.screenshot({ path: path.join(OUTDIR, "plans_ruler_labels_inside.png") });
  }

  // Shot C: rail expanded full hero
  await page.screenshot({ path: path.join(OUTDIR, "rail_expanded.png") });

  // Collapse and re-measure
  await page.click("#today-rail-toggle");
  await page.waitForTimeout(500);

  const collapsed = await page.evaluate(() => {
    const layout = document.getElementById("today-hero-layout");
    const rail = document.getElementById("today-rail");
    const cardsHero = document.getElementById("cards-hero");
    const cards = document.querySelector("#cards-map-slot .cards");
    const today = document.getElementById("today");
    const btn = document.getElementById("today-rail-toggle");
    let ls = null;
    try { ls = localStorage.getItem("satmaps.todayRailCollapsed"); } catch (e) {}
    return {
      railCollapsed: !!(layout && layout.classList.contains("rail-collapsed")),
      railWidth: rail ? Math.round(rail.getBoundingClientRect().width) : null,
      cardsHeroWidth: cardsHero ? Math.round(cardsHero.getBoundingClientRect().width) : null,
      cardCols: cards ? getComputedStyle(cards).gridTemplateColumns.split(" ").length : null,
      todayStillInDom: !!today,
      todayVisibility: today ? getComputedStyle(today).visibility : null,
      ls,
      btnText: btn ? btn.textContent.trim() : null,
      btnExpanded: btn ? btn.getAttribute("aria-expanded") : null,
    };
  });

  await page.screenshot({ path: path.join(OUTDIR, "rail_collapsed_more_cards.png") });

  // Expand again — DOM intact
  await page.click("#today-rail-toggle");
  await page.waitForTimeout(400);
  const reexpanded = await page.evaluate(() => {
    const layout = document.getElementById("today-hero-layout");
    const today = document.getElementById("today");
    return {
      railCollapsed: !!(layout && layout.classList.contains("rail-collapsed")),
      todayChildCount: today ? today.children.length : 0,
      hasPlans: !!(today && today.querySelector(".p-ruler-host")),
    };
  });

  const report = {
    consoleErrors: errs.slice(0, 8),
    measure,
    collapsed,
    reexpanded,
    shots: [
      "chips_zcoil_no_outline_spill.png",
      "plans_ruler_labels_inside.png",
      "rail_expanded.png",
      "rail_collapsed_more_cards.png",
    ].map((n) => {
      const p = path.join(OUTDIR, n);
      return { name: n, bytes: fs.existsSync(p) ? fs.statSync(p).size : 0 };
    }),
  };

  // Pass/fail summary
  const checks = [];
  checks.push({ name: "no console errors", pass: errs.length === 0, detail: errs.slice(0, 3) });
  checks.push({ name: "rail toggle present", pass: !!measure.railTogglePresent });
  checks.push({
    name: "z-chips use border not outline",
    pass: measure.chipsStillOutline === 0 && measure.zChipCount > 0,
    detail: { zChipCount: measure.zChipCount, stillOutline: measure.chipsStillOutline },
  });
  checks.push({
    name: "z-chips inside card chrome",
    pass: measure.chipsOutsideCard === 0,
    detail: { outside: measure.chipsOutsideCard },
  });
  checks.push({
    name: "neighbor chip gap >= 6px",
    pass: measure.minNeighborGap === null || measure.minNeighborGap >= 6,
    detail: measure.minNeighborGap,
  });
  checks.push({
    name: "ruler labels not spilling past host/card (>1px)",
    pass: measure.rulersSpilling === 0,
    detail: { hosts: measure.rulerHostCount, spilling: measure.rulersSpilling },
  });
  checks.push({
    name: "collapse shrinks rail and widens cards",
    pass: collapsed.railCollapsed && collapsed.railWidth <= 40
      && collapsed.cardsHeroWidth > measure.cardsHeroWidth + 50,
    detail: {
      beforeRail: measure.railWidth, afterRail: collapsed.railWidth,
      beforeCards: measure.cardsHeroWidth, afterCards: collapsed.cardsHeroWidth,
      colsBefore: measure.cardCols, colsAfter: collapsed.cardCols,
    },
  });
  checks.push({
    name: "localStorage satmaps.todayRailCollapsed=1 when collapsed",
    pass: collapsed.ls === "1",
  });
  checks.push({
    name: "re-expand keeps #today DOM",
    pass: !reexpanded.railCollapsed && reexpanded.todayChildCount > 0 && reexpanded.hasPlans,
    detail: reexpanded,
  });
  checks.push({
    name: "11px font floor (sampled)",
    pass: measure.minFont === null || measure.minFont >= 10.5,
    detail: measure.minFont,
  });

  report.checks = checks;
  const failed = checks.filter((c) => !c.pass);
  console.log(JSON.stringify(report, null, 2));
  console.log("\n-- summary --");
  for (const c of checks) console.log((c.pass ? "PASS" : "FAIL") + "  " + c.name + (c.detail ? "  " + JSON.stringify(c.detail) : ""));
  console.log(failed.length === 0 ? "\nALL PASS" : "\nFAILED " + failed.length);
  fs.writeFileSync(path.join(OUTDIR, "report.json"), JSON.stringify(report, null, 2));
  await browser.close();
  process.exit(failed.length === 0 ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(1); });
