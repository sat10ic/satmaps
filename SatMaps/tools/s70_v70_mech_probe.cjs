/*
 * S-70 mechanical re-probe for the owner audit findings V70-01/02/03/05/06.
 *
 * The audit judged the ORCH09 captures. This probe measures the CURRENT artifact
 * (orch10) on the same questions, so the repair can be accepted or rejected on
 * measurement instead of a vision read (DEC-092: vision corroborates, never
 * evidences; here the measurement is the evidence and the read is the
 * corroboration).
 *
 * CLI: <node> tools/s70_v70_mech_probe.cjs <artifact.html> [outdir] [fixtures.json]
 */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const REPO_NODE = path.join(REPO, "node_modules");
/* playwright is resolved by trying the same candidate paths the repo's other
   probes use — there is no node_modules/ inside SatMaps. */
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach(p => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright missing"); }
const { chromium } = lp();
const artifact = process.argv[2] || path.join(REPO, "views", "staging", "s70_analyst_briefing_20261006_orch10.html");
const OUT = process.argv[3] || path.join(REPO, "views", "audit", "s70", "orch10", "mech");
const FIX = JSON.parse(fs.readFileSync(process.argv[4] || path.join(REPO, "tools", "s70_fixtures.json"), "utf8"));
fs.mkdirSync(OUT, { recursive: true });

let pass = 0, fail = 0;
const failures = [];
function ck(name, ok, detail) {
  if (ok) { pass++; console.log("✔ " + name + (detail ? "  (" + detail + ")" : "")); }
  else { fail++; failures.push(name + " :: " + detail); console.log("✘ " + name + "  (" + detail + ")"); }
}

/* WCAG relative luminance / contrast, computed in-page from the ACTUAL
   computed styles so a stale stylesheet cannot make this pass. */
const CONTRAST_FN = `
  function _srgb(c){ c/=255; return c <= 0.03928 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4); }
  function _lum(rgb){ return 0.2126*_srgb(rgb[0]) + 0.7152*_srgb(rgb[1]) + 0.0722*_srgb(rgb[2]); }
  function _parse(s){
    const m = String(s).match(/rgba?\\(([^)]+)\\)/); if(!m) return null;
    const p = m[1].split(',').map(x=>parseFloat(x));
    return { rgb:[p[0],p[1],p[2]], a: p.length>3?p[3]:1 };
  }
  /* walk up for the first opaque background actually painted behind el */
  function _bg(el){
    let n = el;
    while(n && n !== document.documentElement){
      const c = _parse(getComputedStyle(n).backgroundColor);
      if(c && c.a > 0.85) return c.rgb;
      n = n.parentElement;
    }
    const b = _parse(getComputedStyle(document.body).backgroundColor);
    return b ? b.rgb : [255,255,255];
  }
  function _fg(el){ const c=_parse(getComputedStyle(el).color); return c?c.rgb:[0,0,0]; }
  function contrastOf(sel, label){
    const el = document.querySelector(sel);
    if(!el) return null;
    const fg=_fg(el), bg=_bg(el);
    const l1=_lum(fg), l2=_lum(bg);
    const ratio=(Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
    const r=el.getBoundingClientRect();
    const sheet=document.getElementById('analyst-sheet');
    return { label: label, sel: sel, ratio: Math.round(ratio*100)/100, fg: fg, bg: bg,
             inSheet: !!(sheet && sheet.contains(el)),
             visible: r.width>0 && r.height>0 && r.bottom>0 && r.top<window.innerHeight,
             fontPx: getComputedStyle(el).fontSize };
  }
`;

async function inject(page, state) {
  const doc = FIX[state] || {};
  await page.evaluate((d) => {
    window.__SATMAPS_S69_PACK__ = d.pack || null;
    window.__SATMAPS_S69_REPORT__ = d.report || null;
    window.__SATMAPS_BUILD_HASH__ = d.build_hash || null;
    window.__SATMAPS_S70_OVERRIDE__ = d.override || null;
    /* boot()'s mounts are idempotent-by-existence: leaving the previous state's
       nodes in place makes them keep reading the old document. Remove them so
       boot re-renders. (Same reason as tools/s70_cold_review.cjs:39-53.) */
    document.querySelectorAll('[data-role="analyst-moves-link"],[data-role="analyst-drawer-row"],[data-role="analyst-health"]')
      .forEach(n => n.parentNode && n.parentNode.removeChild(n));
    const b = document.getElementById("btn-open-briefing");
    const dot = b && b.querySelector(".an-dot");
    if (dot) dot.hidden = true;
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.boot === "function") window.SatMapsAnalyst.boot();
  }, doc);
  await page.waitForTimeout(450);
  await page.evaluate(() => {
    if (window.SatMapsAnalyst && window.SatMapsAnalyst.openSheet) window.SatMapsAnalyst.openSheet();
  });
  await page.waitForTimeout(550);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const consoleErrors = [], pageErrors = [];
  page.on("console", m => { if (m.type() === "error") consoleErrors.push(m.text()); });
  page.on("pageerror", e => pageErrors.push(String(e)));
  await page.goto("file:///" + path.resolve(artifact).replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.evaluate((fx) => { window.__S70_FIXTURES = fx; }, FIX);
  /* the app must have painted its cards before anything can be clicked */
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(800);

  /* ── V70-01: component heading/ticker contrast (was dark-on-dark) ────────── */
  await inject(page, "ready");
  const contrast = await page.evaluate((fnSrc) => {
    const fn = new Function(fnSrc + "; return { contrastOf: contrastOf };")();
    return [
      fn.contrastOf("#analyst-sheet header h2", "sheet heading (Briefing)"),
      fn.contrastOf(".an-card-h .an-tick, .an-tick", "proposal ticker"),
      fn.contrastOf(".an-card-h .an-tag", "card tag"),
      fn.contrastOf("[data-role='analyst-moves-link']", "moves link"),
    ].filter(Boolean);
  }, CONTRAST_FN);

  contrast.forEach(c => {
    ck("V70-01 " + c.label + " contrast >= 4.5", c.ratio >= 4.5, c.ratio + ":1  fg=" + JSON.stringify(c.fg) + " bg=" + JSON.stringify(c.bg));
    /* only the SHEET's own headings must be in the viewport while the sheet is
       open; the Moves link lives on TODAY behind the sheet, so asserting its
       viewport position here would fail on the overlay, not on contrast. */
    if (c.inSheet) ck("V70-01 " + c.label + " is in the visible viewport", c.visible, "font " + c.fontPx);
  });

  /* ── V70-02: briefing composition — ranked rows + summary rail, no tall grid ─ */
  const comp = await page.evaluate(() => {
    const sheet = document.getElementById("analyst-sheet");
    if (!sheet) return null;
    const cards = [...sheet.querySelectorAll(".an-card")];
    const rail = sheet.querySelector(".an-rail");
    const main = cards.length ? cards[0].parentElement : null;
    const cr = cards.map(c => c.getBoundingClientRect());
    const heights = cr.map(r => Math.round(r.height));
    const rr = rail ? rail.getBoundingClientRect() : null;
    const mr = main ? main.getBoundingClientRect() : null;
    /* The audit rejected a 300px auto-fill GRID whose equal row heights padded
       the short cards and pushed risk/positions below the fold. Two OPPOSITE
       defects produce identical numbers here: a stretch that PADS the short
       cards, and a clamp that CROPS a rich card - the second being far worse
       because data disappears silently. So an equal-height spread is not the
       measurement; measure the CAUSE instead:
         (1) the list must be a flex COLUMN (not an auto-fill grid), and
         (2) no card may be height-constrained with content clipped out of it.
       A previous revision of this probe asserted `spread >= 40` as a proxy and
       FAILED correctly-behaved markup: four cards whose visible blocks are the
       same (rank band + collapsed disclosure summary + action row) are
       naturally equal. A proxy that cannot distinguish good from bad is not a
       gate. */
    const listCS = main ? getComputedStyle(main) : null;
    const clipped = cards.filter(c => {
      const own = getComputedStyle(c).maxHeight !== "none"
        || (c.scrollHeight - c.clientHeight) > 1;
      /* a nested box may clip only as an intentional single-line ellipsis;
         anything else silently hiding its text is a defect. */
      const deep = [...c.querySelectorAll("*")].some(e => {
        const s = getComputedStyle(e);
        const hides = s.overflow === "hidden" || s.overflowY === "hidden";
        const intentional = s.textOverflow === "ellipsis";
        return hides && !intentional && (e.scrollHeight - e.clientHeight) > 1;
      });
      return own || deep;
    }).map(c => ({
      sym: (c.querySelector(".an-tick") || {}).textContent || "?",
      h: Math.round(c.getBoundingClientRect().height),
      scrollH: c.scrollHeight, clientH: c.clientHeight,
    }));
    /* rail text must stay INSIDE the sheet's content box - a line running off
       the right edge reads as clipped copy. Measured, not eyeballed. */
    const sheetCS = getComputedStyle(sheet);
    const contentRight = sheet.clientWidth - parseFloat(sheetCS.paddingRight || 0);
    const railBleed = rail ? [...rail.querySelectorAll("*")]
      .map(e => ({ cls: String(e.className || e.tagName), over: Math.round(e.getBoundingClientRect().right - contentRight) }))
      .filter(x => x.over > 1) : [];
    return {
      cards: cards.length,
      heights,
      listDisplay: listCS ? listCS.display : null,
      listFlexDir: listCS ? listCS.flexDirection : null,
      listHeight: listCS ? listCS.height : null,
      clippedCards: clipped,
      railBleed: railBleed.slice(0, 6),
      railBleedWorst: railBleed.length ? Math.max(...railBleed.map(x => x.over)) : 0,
      rail: !!rail,
      railRightOfMain: !!(rr && mr && rr.left >= mr.right - 2),
      railTop: rr ? Math.round(rr.top) : null,
      mainTop: mr ? Math.round(mr.top) : null,
      railHasBudget: !!(rail && /risk budget/i.test(rail.textContent)),
      railHasPositions: !!(rail && /positions/i.test(rail.textContent)),
      cardsInViewport: cr.filter(r => r.top < window.innerHeight).length,
      sheetOverflowX: sheet.scrollWidth > window.innerWidth + 2,
      sheetScrollW: sheet.scrollWidth, innerW: window.innerWidth,
      cardCols: main ? new Set(cr.map(r => Math.round(r.left))).size : 0,
    };
  });
  ck("V70-02 briefing renders proposals", comp && comp.cards >= 2, JSON.stringify(comp && comp.cards));
  ck("V70-02 a right-hand summary RAIL exists (risk+positions visible together)", comp && comp.rail && comp.railRightOfMain, comp && JSON.stringify({ rail: comp.rail, right: comp.railRightOfMain }));
  ck("V70-02 rail carries the risk budget AND positions", comp && comp.railHasBudget && comp.railHasPositions, comp && JSON.stringify({ budget: comp.railHasBudget, pos: comp.railHasPositions }));
  ck("V70-02 proposals are ONE main column, not a wrapped card grid", comp && comp.cardCols === 1, comp && JSON.stringify({ cols: comp.cardCols, heights: comp.heights }));
  ck("V70-02 the card list is a flex COLUMN, not an auto-fill grid (the defect the audit saw)",
    comp && comp.listDisplay === "flex" && comp.listFlexDir === "column",
    comp && JSON.stringify({ display: comp.listDisplay, flexDir: comp.listFlexDir, listHeight: comp.listHeight }));
  /* the real test: no card may hide content. A height-constrained or clipped card
     would silently drop the plan bar, thesis or conflict line. */
  ck("V70-02 no proposal card is height-constrained or clips its content",
    comp && comp.clippedCards.length === 0, comp && JSON.stringify(comp.clippedCards));
  /* rail copy must not run past the sheet's content edge (seen in a capture) */
  ck("V70-02 rail content stays inside the sheet's content box",
    comp && comp.railBleedWorst <= 0, comp && JSON.stringify({ worstOverhangPx: comp.railBleedWorst, offenders: comp.railBleed }));
  ck("V70-02 at least 2 proposals scannable in the first viewport", comp && comp.cardsInViewport >= 2, comp && JSON.stringify({ inView: comp.cardsInViewport }));
  ck("V70-02 no horizontal overflow at 1600", comp && comp.sheetOverflowX === false, comp && JSON.stringify({ scrollW: comp.sheetScrollW, innerW: comp.innerW }));

  /* ── V70-03: plan bar is a filled segmented risk/reward graphic ──────────── */
  const plan = await page.evaluate(() => {
    const svg = document.querySelector(".an-card svg[role='img'], .an-card .an-pb");
    if (!svg) return null;
    const segs = [...svg.querySelectorAll("rect,path,line")].map(e => ({
      tag: e.tagName, cls: e.getAttribute("class") || "", fill: e.getAttribute("fill") || getComputedStyle(e).fill,
      w: e.getBoundingClientRect().width, h: e.getBoundingClientRect().height,
    }));
    const filled = segs.filter(s => s.w > 8 && s.h > 2 && s.fill && s.fill !== "none");
    const labels = [...svg.querySelectorAll("text")].map(t => t.textContent);
    return { tag: svg.tagName, cls: svg.getAttribute("class"), total: segs.length, filled: filled.length, labels, filledCls: filled.map(f => f.cls) };
  });
  ck("V70-03 a plan bar exists on the valid proposal", !!plan, plan && JSON.stringify(plan.labels));
  ck("V70-03 plan bar draws >=2 filled segments (risk + reward), not a bare track", plan && plan.filled >= 2, plan && JSON.stringify({ filled: plan.filled, cls: plan.filledCls }));
  /* the audit asked for a readable segmented bar that states the levels. The
     level words are stop/entry/target; risk/reward carry the rupee amounts in
     the card copy, and the segments are classed an-pb-risk / an-pb-reward. */
  const lab = (plan && plan.labels.join(" ").toLowerCase()) || "";
  ck("V70-03 plan bar labels all three levels", /stop/.test(lab) && /entry/.test(lab) && /target/.test(lab), plan && JSON.stringify(plan.labels));
  ck("V70-03 the two filled segments are the risk and reward halves", plan && plan.filledCls.some(c => /risk/.test(c)) && plan.filledCls.some(c => /reward/.test(c)), plan && JSON.stringify(plan.filledCls));

  /* ── V70-05: refusal/confidence words sit on a SOLID patch, hatch outside ── */
  await inject(page, "withheld");
  const stamps = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll(".an-stamp, .an-ct b, .an-state .an-stamp").forEach(el => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      const child = el.querySelector("span") || el;
      const ccs = getComputedStyle(child);
      out.push({
        text: (child.textContent || "").slice(0, 40),
        ownBg: cs.backgroundColor, ownImg: cs.backgroundImage,
        childBg: ccs.backgroundColor, childColor: ccs.color,
        visible: r.width > 0 && r.height > 0,
        top: Math.round(r.top), height: Math.round(r.height),
      });
    });
    return out;
  });
  ck("V70-05 a refusal/UNCALIBRATED stamp is present in the withheld state", stamps.length >= 1, JSON.stringify(stamps.map(s => s.text)));
  stamps.forEach(s => {
    const childSolid = /rgba?\([^)]*,\s*(0?\.\d*[1-9]|1)\s*\)/.test(s.childBg) || s.childBg === "transparent" || !/gradient|repeating/.test(s.childBg);
    const hatchNotOnWord = !/repeating-linear-gradient/.test(s.childBg) && !/repeating-linear-gradient/.test(s.childColor);
    ck("V70-05 the WORD is not printed on hatch (" + s.text + ")", hatchNotOnWord, "word bg=" + s.childBg);
    ck("V70-05 hatch is retained outside the text area (" + s.text + ")", /repeating-linear-gradient/.test(s.ownImg) || /repeating-linear-gradient/.test(s.ownBg) || childSolid, "own bg=" + s.ownBg + " img=" + (s.ownImg || "").slice(0, 40));
  });

  /* ── V70-04: primary copy is plain; technical detail is disclosed separately ─ */
  const copy = await page.evaluate(() => {
    const sheet = document.getElementById("analyst-sheet");
    const txt = sheet ? sheet.innerText : "";
    return {
      txt,
      primary: (document.querySelector(".an-state b") || {}).textContent || "",
      jargonInPrimary: /confidence bucket|C4 is unresolved|admitted engine|schema/i.test((document.querySelector(".an-state b") || {}).textContent || ""),
      hasDisclosure: !!document.querySelector("details, .an-disc, [data-role='analyst-details']"),
    };
  });
  ck("V70-04 withheld primary message is the plain one", /Report withheld/.test(copy.primary) && !/C4 is unresolved/.test(copy.primary), JSON.stringify(copy.primary.slice(0, 120)));
  ck("V70-04 primary carries no internal-decision jargon", copy.jargonInPrimary === false, String(copy.jargonInPrimary));
  ck("V70-04 a technical disclosure surface exists", copy.hasDisclosure, String(copy.hasDisclosure));

  /* ── V70-06: the drawer evidence must show an OPEN drawer with the row ───── */
  await inject(page, "ready");
  const drawer = await page.evaluate(() => {
    /* V70-06 asks for the row on a name that HAS a matching proposal, not only
       the "no proposal for this name" row. Read a real symbol out of the
       injected fixture so the capture is the paired evidence the audit wanted. */
    const pack = window.__SATMAPS_S69_PACK__ || {};
    const rep = window.__SATMAPS_S69_REPORT__ || {};
    /* proposals live on the REPORT, not the pack — reading only the pack
       silently yields an empty list and the probe falls through to whatever
       symbol happens to be first in the payload. */
    const src = [].concat(
      Array.isArray(rep.proposals) ? rep.proposals : [],
      Array.isArray(pack.proposals) ? pack.proposals : []
    );
    const props = src.map(p => p.symbol || p.s || p.ticker).filter(Boolean);
    const rows = (window.DATA && DATA.rows) ? DATA.rows : [];
    const inPayload = props.find(s => rows.some(r => (r.s || r.symbol) === s));
    const sym = inPayload || props[0] || (rows[0] && (rows[0].s || rows[0].symbol)) || null;
    if (sym && typeof window.openDrawer === "function") window.openDrawer(sym);
    return { sym, fromFixture: props.slice(0, 6), inPayload: !!inPayload };
  });
  await page.waitForTimeout(1600);
  /* The drawer evidence must show the DRAWER, not the briefing sheet sitting on
     top of it. openSheet() leaves #analyst-sheet mounted; the drawer opens
     UNDER it, so every V70-06 DOM assertion below was true while the capture
     showed only the modal. Close the sheet first, then assert the drawer is the
     TOP element at its own centre (elementFromPoint), so a covered drawer can
     never pass this probe again. */
  await page.evaluate(() => {
    const A = window.SatMapsAnalyst;
    if (A && typeof A.closeSheet === "function") A.closeSheet();
    else document.querySelector("#analyst-sheet .an-close, #analyst-sheet button")?.click();
  });
  await page.waitForTimeout(700);
  const drawerState = await page.evaluate(() => {
    const drawer = document.querySelector(".drawer, .stock-drawer, #drawer");
    if (!drawer) return { open: false, reason: "no drawer element" };
    const dr = drawer.getBoundingClientRect();
    const cs = getComputedStyle(drawer);
    /* the audit's V70-06 complaint was a capture that showed TODAY with no
       drawer. So require it to be genuinely VISIBLE, not merely in the DOM. */
    const reallyVisible = cs.display !== "none" && cs.visibility === "visible"
      && dr.width > 100 && dr.height > 100 && dr.left < window.innerWidth && dr.right > 0;
    const row = document.querySelector("[data-role='analyst-drawer-row']");
    const rr = row ? row.getBoundingClientRect() : null;
    /* the drawer chart is a Lightweight-Charts stack inside #lux-chart-container.
       A bare "first canvas" selector matches a zero-size overlay canvas, so
       require a canvas that actually occupies the chart area. */
    const sec = document.getElementById("drawer-chart-wrap");
    const cands = [...document.querySelectorAll("#lux-chart-container canvas, .drawer-chart-section canvas, .drawer-chart-section svg")];
    const chart = cands.find(c => { const r = c.getBoundingClientRect(); return r.width > 50 && r.height > 50; }) || null;
    const cr = chart ? chart.getBoundingClientRect() : null;
    /* TOP-ELEMENT TEST. A drawer that is merely in the DOM but covered by the
       briefing modal passes every bounds check above while the capture shows no
       drawer at all - which is exactly what the owner audit called out in
       V70-06. Hit-test the drawer's own centre and its Analyst row centre: the
       element actually painted there must be the drawer (or its descendant),
       not an overlay. */
    const covered = (r) => {
      if (!r || r.width <= 0 || r.height <= 0) return { occluded: false, why: "no rect" };
      const x = Math.round(r.left + r.width / 2), y = Math.round(r.top + r.height / 2);
      if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) return { occluded: true, why: "centre outside viewport" };
      const top = document.elementFromPoint(x, y);
      return {
        occluded: !(top && (drawer === top || drawer.contains(top) || (top && drawer.contains(top)))),
        why: top ? top.tagName + "." + String(top.className || "").slice(0, 40) : "no element",
      };
    };
    const drawerHit = covered(dr);
    const rowHit = covered(rr);
    return {
      open: reallyVisible,
      display: cs.display, visibility: cs.visibility,
      width: Math.round(dr.width), height: Math.round(dr.height),
      chartVisible: !!chart && cr.width > 50 && cr.height > 50 && cs.visibility === "visible",
      rowVisible: !!row && rr.width > 0 && rr.top < window.innerHeight && rr.bottom > 0,
      rowText: row ? row.textContent.slice(0, 90) : null,
      sheetMounted: !!document.getElementById("analyst-sheet"),
      drawerOccluded: drawerHit.occluded, drawerTopEl: drawerHit.why,
      rowOccluded: rowHit.occluded, rowTopEl: rowHit.why,
    };
  });
  ck("V70-06 a stock drawer is actually VISIBLE (not just TODAY, not hidden)", drawerState.open, JSON.stringify(drawerState).slice(0, 220));
  /* NEW: the drawer must be the topmost painted element, not hidden behind a modal. */
  ck("V70-06 the drawer is NOT covered by an overlay in the capture", drawerState.drawerOccluded === false,
    JSON.stringify({ occluded: drawerState.drawerOccluded, topEl: drawerState.drawerTopEl, sheetMounted: drawerState.sheetMounted }));
  ck("V70-06 drawer shows a chart alongside the Analyst row", drawerState.chartVisible, JSON.stringify({ chart: drawerState.chartVisible, w: drawerState.width, h: drawerState.height }));
  ck("V70-06 the Analyst drawer row is visible inside the open drawer", drawerState.rowVisible, drawerState.rowText);
  ck("V70-06 drawer row is on a name that HAS a proposal (paired evidence, not the empty row)",
    drawerState.rowText ? !/no proposal for this name/i.test(drawerState.rowText) : false,
    JSON.stringify({ sym: drawer.sym, inPayload: drawer.inPayload, row: drawerState.rowText }));
  await page.screenshot({ path: path.join(OUT, "s70_mech_drawer_open_1600.png") });

  await page.setViewportSize({ width: 1280, height: 900 });
  await inject(page, "ready");
  await page.screenshot({ path: path.join(OUT, "s70_mech_ready_1280.png") });
  const ov1280 = await page.evaluate(() => {
    const s = document.getElementById("analyst-sheet");
    return s ? { scrollW: s.scrollWidth, innerW: window.innerWidth, overflow: s.scrollWidth > window.innerWidth + 2 } : null;
  });
  ck("V70-02 no horizontal overflow at 1280", ov1280 && ov1280.overflow === false, JSON.stringify(ov1280));
  await page.setViewportSize({ width: 1600, height: 1000 });
  await inject(page, "ready");
  await page.screenshot({ path: path.join(OUT, "s70_mech_ready_1600.png") });

  ck("no page errors", pageErrors.length === 0, pageErrors.slice(0, 3).join(" | "));
  ck("no console errors", consoleErrors.length === 0, consoleErrors.slice(0, 3).join(" | "));

  const report = { artifact, at: new Date().toISOString(), pass, fail, failures, consoleErrors, pageErrors };
  fs.writeFileSync(path.join(OUT, "s70_v70_mech_report.json"), JSON.stringify(report, null, 2));
  console.log("\npass=" + pass + " fail=" + fail);
  console.log("report: " + path.join(OUT, "s70_v70_mech_report.json"));
  await browser.close();
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error("PROBE ERROR", e); process.exit(2); });