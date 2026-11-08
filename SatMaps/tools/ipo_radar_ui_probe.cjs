// SUPERSEDED 2026-09-23: this probe measured the FIRST IR readout (.nl-rowsum/.nl-agebar/
// .nl-micro/.nl-pill/.nl-newmark), which the owner's redesign REPLACED with the P3-70
// scouting strip. Its failures are by design. The live probe is tools/ir_ui_probe.cjs
// (115 checks). Kept for history only - do not chase its reds.
#!/usr/bin/env node
/* tools/ipo_radar_ui_probe.cjs — P3-08 item 5 (IR2-UI lane U1) design-lens probe.
 *
 * What it proves (DOM + pixel verdicts, never eyeball-only) for the fresh-IPO
 * `New listings` scouting strip in ui/js/app.js + ui/html/shell.html + ui/css/app.css:
 *
 *   1. the strip is ABSENT (no shell, no placeholder, no console error) when
 *      payload.ipoRadar is missing, and PRESENT when it is there;
 *   2. <= 3 rows per lane, two separate lanes, Mainboard the default and SME one
 *      click away, lane counts read from lanes.<lane>.count;
 *   3. every row carries non-empty three-state lamp TEXT (never colour alone) and
 *      no row fakes green while readyEnabled is false;
 *   4. a null vsNiftyPct prints the literal word `unavailable` (plus a reason);
 *      other nulls print `—` plus a reason, never 0;
 *   5. an empty microchart prints `no price data yet` — never a zero-candle chart;
 *   6. clicking a row opens the chart via the existing openChartWorkspace(sym) and
 *      reveals the evidence panel (blockingReason first, then stages[] as rungs
 *      with pass/fail text and clause text);
 *   7. SME rows are never rendered inside the Part K plan cards, and the existing
 *      regime caps 8/5/3 still come from their old source (SatMapsFZ.fzZone), with
 *      the strip's payload deleted and the cap unchanged;
 *   8. the age bar is a STATIC width (no animation/transition) matching
 *      ageSessions/windowSessions, the arrival pulse runs once and is switched off
 *      entirely under reduced motion (the NEW marker stays);
 *   9. no console/page errors, no text collision or overflow in the strip at
 *      1440x900 and 1258x622 (CDP Emulation.setDeviceMetricsOverride), and the
 *      lamp text clears 4.5:1 contrast on its own surface.
 *
 * Usage
 *   node tools/ipo_radar_ui_probe.cjs --inject <preview.html> <out_with_radar.html>
 *   node tools/ipo_radar_ui_probe.cjs [--with <html>] [--without <html>]
 *                                     [--shots <dir>] [--no-shots] [--json <path>]
 * Exit 0 only when 0 checks failed. A `RECEIPT:` line always prints.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const ARCH = path.join(REPO, "design", "archive", "market_map_check_20260921");
const DEFAULT_WITH = path.join(ARCH, "ir2ui_stub_radar.html");
const DEFAULT_WITHOUT = path.join(ARCH, "ir2ui_stub_noradar.html");
const DEFAULT_SHOTS = ARCH;
// The frozen stub the previews were cut from (recorded before the builder lane's
// parallel rebuild could swap the artifact under this gate).
const FROZEN_STUB_SHA = "0fbc013d2de2c29f0d6fe1172db797bffddd3f6834a1a374a74c6fe61353a6cb";

const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");
const short = (s) => String(s).slice(0, 16);

// ---------------------------------------------------------------------------
// The synthetic payload.ipoRadar fixture (contract §2 shape, §3 invariants:
// readyEnabled false, no green, nulls never zero, <=3 rows per lane, one SME row
// with null vsNiftyPct, one row with nearMiss + failedClause, one row with an
// empty microchart, lanes.<lane>.count larger than the rendered rows).
// ---------------------------------------------------------------------------
const FIXTURE = {
  schema: 1,
  session: "2026-09-22",
  windowSessions: 15,
  readyEnabled: false,
  capacityRule: {
    name: "IPO_CAPACITY_RULE",
    status: "provisional",
    basis: "exchange-reported daily turnover",
    listingDayExcluded: true,
    formula: "safeTurnover = min(median(last three non-listing sessions), latest session turnover)",
    note: "provisional early-life capacity rule; Ready stays disabled until point-in-time IPO replays validate it",
  },
  laneOrder: ["mainboard", "sme"],
  lanes: {
    mainboard: {
      label: "Mainboard",
      count: 4,
      rows: [
        {
          symbol: "KANOHAR",
          origin: "mainboard",
          mapped: true,
          listed: "2026-09-16",
          ageSessions: 5,
          identityState: "verified",
          issuePrice: 632.0,
          listingDayClose: 751.5,
          firstClose: 751.5,
          sinceFirstClosePct: 12.4,
          vsNiftyPct: 3.1,
          positiveCloses: 4,
          closeLocation: 0.62,
          turnover3dCr: 41.7,
          microchart: [[739.0, 760.0, 731.0, 751.5], [751.5, 772.0, 748.0, 768.0], [768.0, 790.0, 762.0, 787.5], [787.5, 801.0, 779.0, 796.0], [796.0, 812.0, 788.5, 809.5]],
          stage: "Watch",
          lamp: "amber",
          pattern: {
            state: "J-curve watch",
            nearMiss: true,
            failedClause: "third range 4.1% not below the previous 3.8%",
            pivot: 812.0,
            stop: 788.5,
            distancePct: 0.3,
            distanceRangeMult: 0.4,
          },
          stages: [
            { name: "Discover", pass: true, clause: "new listing identity, age 0-15 sessions", value: "age 5" },
            { name: "Early demand", pass: true, clause: "first-close premium positive, closes above the listing-day close", value: "+12.4%" },
            { name: "Formation", pass: false, clause: "J-curve: each of the last 3 ranges below the one before, plus an inside bar", value: "4.1% > 3.8%" },
            { name: "Supply absorption", pass: false, clause: "3-bar quiet sequence with a higher low", value: "2 of 3" },
            { name: "Relative demand", pass: true, clause: "since-listing return minus Nifty 50 on equal windows", value: "+3.1%" },
            { name: "Pivot and extension", pass: false, clause: "a valid tight-area / inside-bar pivot below the close", value: "no pivot" },
            { name: "Tradeability", pass: false, clause: "observed early liquidity passing the benchmark", value: "3 sessions needed" },
          ],
          rank: 1,
          rankEvidence: { pivotDefended: false, contractionBars: 0, ownDemandPct: 12.4, sinceListingRsPct: 3.1, turnoverOk: true, penalties: ["upper circuit 2026-09-18"] },
          firstSeenAt: "2026-09-23",
          newArrival: true,
          whyHere: "day 5, +12.4% from the first close, 4 of 5 closes positive, return measured on an equal window",
          whyNotReady: "no controlled entry yet: the third range 4.1% is not below the previous 3.8%",
          blockingReason: "no controlled entry yet",
        },
        {
          symbol: "NOVAALL",
          origin: "mainboard",
          mapped: true,
          listed: "2026-09-18",
          ageSessions: 3,
          identityState: "provisional",
          issuePrice: 214.0,
          listingDayClose: 240.0,
          firstClose: 240.0,
          sinceFirstClosePct: 4.8,
          vsNiftyPct: 1.2,
          positiveCloses: 2,
          closeLocation: 0.41,
          turnover3dCr: 9.6,
          microchart: [[240.0, 249.0, 236.0, 245.0], [245.0, 252.0, 241.0, 248.0], [248.0, 254.0, 244.0, 251.5]],
          stage: "Developing",
          lamp: "amber",
          pattern: { state: "Base watch", nearMiss: false, failedClause: null, pivot: 254.0, stop: 241.0, distancePct: 1.0, distanceRangeMult: null },
          stages: [
            { name: "Discover", pass: true, clause: "new listing identity, age 0-15 sessions", value: "age 3" },
            { name: "Early demand", pass: true, clause: "first-close premium positive, closes above the listing-day close", value: "+4.8%" },
            { name: "Formation", pass: false, clause: "3-7 bars: J-curve or flag", value: "3 bars, no contraction" },
            { name: "Tradeability", pass: false, clause: "provisional identity forbids Ready", value: "provisional" },
          ],
          rank: 2,
          rankEvidence: { pivotDefended: false, contractionBars: 0, ownDemandPct: 4.8, sinceListingRsPct: 1.2, turnoverOk: true, penalties: [] },
          firstSeenAt: "2026-09-23",
          newArrival: false,
          whyHere: "day 3, +4.8% from the first close, 2 of 3 closes positive, provisional identity badge shown",
          whyNotReady: "provisional identity: the listing date cannot be confirmed yet",
          blockingReason: "provisional identity",
        },
        {
          symbol: "GLASSWALL",
          origin: "mainboard",
          mapped: false,
          listed: "2026-09-16",
          ageSessions: 5,
          identityState: "verified",
          issuePrice: 182.0,
          listingDayClose: 214.85,
          firstClose: null,
          sinceFirstClosePct: null,
          vsNiftyPct: 1.8,
          positiveCloses: null,
          closeLocation: null,
          turnover3dCr: null,
          microchart: [],
          stage: "Unsafe",
          lamp: "red",
          pattern: { state: "No contraction yet", nearMiss: false, failedClause: null, pivot: null, stop: null, distancePct: null, distanceRangeMult: null },
          stages: [
            { name: "Discover", pass: true, clause: "new listing identity, age 0-15 sessions", value: "age 5" },
            { name: "Early demand", pass: false, clause: "mapped price series with a first EOD close", value: "unmapped" },
            { name: "Tradeability", pass: false, clause: "circuit band / locked tape check", value: "upper circuit 2026-09-18" },
          ],
          rank: 3,
          rankEvidence: { pivotDefended: false, contractionBars: 0, ownDemandPct: null, sinceListingRsPct: 1.8, turnoverOk: false, penalties: ["upper circuit 2026-09-18", "unmapped to the price universe"] },
          firstSeenAt: "2026-09-23",
          newArrival: false,
          whyHere: "day 5, circuit-ladder tape: no close measured yet because the name is not mapped to a price series",
          whyNotReady: "unmapped: no EOD close in our own price data, so no first close and no observed turnover",
          blockingReason: "unmapped to the price universe",
        },
      ],
    },
    sme: {
      label: "SME",
      count: 2,
      rows: [
        {
          symbol: "SMETECH",
          origin: "sme",
          mapped: true,
          listed: "2026-09-18",
          ageSessions: 3,
          identityState: "verified",
          issuePrice: 96.0,
          listingDayClose: 108.5,
          firstClose: 108.5,
          sinceFirstClosePct: 6.1,
          vsNiftyPct: null,
          positiveCloses: 2,
          closeLocation: 0.55,
          turnover3dCr: 7.4,
          microchart: [[108.5, 112.0, 106.0, 110.0], [110.0, 115.5, 109.0, 114.0], [114.0, 118.0, 112.5, 115.5]],
          stage: "Watch",
          lamp: "amber",
          pattern: { state: "Base watch", nearMiss: false, failedClause: null, pivot: 118.0, stop: 112.5, distancePct: 2.2, distanceRangeMult: 1.1 },
          stages: [
            { name: "Discover", pass: true, clause: "new listing identity, age 0-15 sessions", value: "age 3" },
            { name: "Early demand", pass: true, clause: "first-close premium positive", value: "+6.1%" },
            { name: "Relative demand", pass: false, clause: "since-listing return minus Nifty 50 on equal windows", value: "unavailable" },
            { name: "Tradeability", pass: false, clause: "SME lot size and trading mode verified", value: "market lot unknown" },
          ],
          rank: 1,
          rankEvidence: { pivotDefended: false, contractionBars: 1, ownDemandPct: 6.1, sinceListingRsPct: null, turnoverOk: true, penalties: ["SME market lot unverified"] },
          firstSeenAt: "2026-09-23",
          newArrival: false,
          whyHere: "day 3, +6.1% from the first close, 2 of 3 closes positive, observed turnover 7.4 Cr",
          whyNotReady: "SME market lot is not confirmed, so no affordable whole-lot check exists yet",
          blockingReason: "SME lot size unverified",
        },
        {
          symbol: "SMEFRESH",
          origin: "sme",
          mapped: true,
          listed: "2026-09-19",
          ageSessions: 2,
          identityState: "provisional",
          issuePrice: 61.0,
          listingDayClose: 66.0,
          firstClose: 66.0,
          sinceFirstClosePct: 1.5,
          vsNiftyPct: 0.4,
          positiveCloses: 1,
          closeLocation: 0.3,
          turnover3dCr: null,
          microchart: [[66.0, 68.5, 64.0, 67.0], [67.0, 69.0, 65.5, 67.2]],
          stage: "Developing",
          lamp: "amber",
          pattern: { state: "No contraction yet", nearMiss: true, failedClause: "2 bars: a J-curve needs 3 shrinking ranges", pivot: null, stop: null, distancePct: null, distanceRangeMult: null },
          stages: [
            { name: "Discover", pass: true, clause: "new listing identity, age 0-15 sessions", value: "age 2" },
            { name: "Formation", pass: false, clause: "3-7 bars: J-curve or flag", value: "2 bars" },
            { name: "Tradeability", pass: false, clause: "at least 3 priced sessions", value: "2 sessions" },
          ],
          rank: 2,
          rankEvidence: { pivotDefended: false, contractionBars: 0, ownDemandPct: 1.5, sinceListingRsPct: 0.4, turnoverOk: false, penalties: [] },
          firstSeenAt: "2026-09-23",
          newArrival: true,
          whyHere: "day 2, +1.5% from the first close, one positive close, too early for a measured turnover",
          whyNotReady: "2 bars: an IPO J-curve needs three shrinking ranges",
          blockingReason: "too few priced sessions",
        },
      ],
    },
  },
  audit: {
    freshNames: 5, mapped: 4, unmapped: 1, mainboard: 3, sme: 2, ready: 0, watch: 3,
    extended: 0, unsafe: 1, identityConflict: 0, invalidated: 0, noPivot: 3,
  },
};
// `fresh` = the click/audit list (every fresh name, newest listing first)
FIXTURE.fresh = [].concat(FIXTURE.lanes.mainboard.rows, FIXTURE.lanes.sme.rows);

// ---------------------------------------------------------------------------
// args
// ---------------------------------------------------------------------------
function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

function injectFixture(inPath, outPath) {
  const html = fs.readFileSync(inPath, "utf8");
  const marker = "const DATA = window.DATA = ";
  const at = html.indexOf(marker);
  if (at === -1) throw new Error("payload marker not found in " + inPath);
  let i = at + marker.length;
  while (i < html.length && html[i] !== "{") i++;
  if (html[i] !== "{") throw new Error("payload object start not found");
  const payload = JSON.stringify(FIXTURE).replace(/<\//g, "<\\/");
  const out = html.slice(0, i + 1) + '"ipoRadar":' + payload + "," + html.slice(i + 1);
  fs.writeFileSync(outPath, out, "utf8");
  const buf = fs.readFileSync(outPath);
  return { out: outPath, bytes: buf.length, sha256: sha256(buf), fixture_symbols: FIXTURE.lanes.mainboard.rows.map((r) => r.symbol).concat(FIXTURE.lanes.sme.rows.map((r) => r.symbol)) };
}

// ---------------------------------------------------------------------------
// browser harness
// ---------------------------------------------------------------------------
function loadPlaywright() {
  const cands = [
    path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
    "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright",
    path.join(REPO, "node_modules", "playwright"),
    "playwright",
  ];
  const tried = [];
  for (const c of cands) { try { return require(c); } catch (e) { tried.push(c); } }
  throw new Error("playwright not resolvable: " + tried.join(", "));
}

const IN_PAGE_HELPERS = `
  function _parseColour(s) {
    const m = String(s).match(/rgba?\\(([^)]+)\\)/);
    if (!m) return null;
    const p = m[1].split(",").map((x) => parseFloat(x));
    return { rgb: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 };
  }
  function _lum(rgb) {
    const c = rgb.map((v) => { v = v / 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function _bgOf(el) {
    // composite the stack of backgrounds up to the first opaque one. A translucent
    // layer (e.g. a mid-flight pulse tint) is composited over the base instead of
    // being mistaken for the page background.
    const layers = [];
    let n = el;
    while (n && n.nodeType === 1) {
      const c = _parseColour(getComputedStyle(n).backgroundColor);
      if (c && c.a > 0.02) {
        layers.push(c);
        if (c.a >= 0.98) break;
      }
      n = n.parentElement;
    }
    let base = [10, 14, 19];
    if (layers.length && layers[layers.length - 1].a >= 0.98) base = layers.pop().rgb;
    for (let i = layers.length - 1; i >= 0; i--) {
      const l = layers[i];
      base = [0, 1, 2].map((k) => Math.round(l.rgb[k] * l.a + base[k] * (1 - l.a)));
    }
    return base;
  }
  function _contrast(fg, bg) {
    const a = _lum(fg), b = _lum(bg);
    const hi = Math.max(a, b), lo = Math.min(a, b);
    return (hi + 0.05) / (lo + 0.05);
  }
  function _rectsOverlap(a, b) {
    const x = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    const y = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    return (x > 0.5 && y > 0.5) ? Math.round(x * y) : 0;
  }
`;

function makeRunner(checks) {
  return {
    ok(name, cond, detail) {
      checks.push({ name, ok: !!cond, detail: detail === undefined ? null : detail });
      return !!cond;
    },
    eq(name, got, want, detail) {
      const ok = JSON.stringify(got) === JSON.stringify(want);
      checks.push({ name, ok, detail: ok ? (detail || null) : { got, want, note: detail || null } });
      return ok;
    },
  };
}

async function auditViewport(page, width, height, label, shots, opts) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  await page.waitForTimeout(350);
  return { cdp, width, height, label };
}

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------
(async () => {
  const { pos, flags } = parseArgs(process.argv.slice(2));

  if (flags.inject) {
    // accepted forms: `--inject <preview.html> <out.html>` or `--inject <preview.html> --out <out.html>`
    const inPath = typeof flags.inject === "string" ? String(flags.inject) : pos[0];
    const outPath = typeof flags.inject === "string" ? (pos[0] || flags.out) : (pos[1] || flags.out);
    if (!inPath || !outPath) throw new Error("usage: --inject <preview.html> <out.html>");
    const res = injectFixture(inPath, outPath);
    console.log(JSON.stringify({ mode: "inject", ...res, fixture_readyEnabled: FIXTURE.readyEnabled, rows: { mainboard: FIXTURE.lanes.mainboard.rows.length, sme: FIXTURE.lanes.sme.rows.length } }, null, 1));
    return;
  }

  const withPath = flags.with ? path.resolve(String(flags.with)) : DEFAULT_WITH;
  const withoutPath = flags.without ? path.resolve(String(flags.without)) : DEFAULT_WITHOUT;
  const shotsDir = flags.shots ? path.resolve(String(flags.shots)) : DEFAULT_SHOTS;
  const wantShots = !flags["no-shots"];
  const checks = [];
  const R = makeRunner(checks);
  const receipt = { started_at: new Date().toISOString(), with: withPath, without: withoutPath, shots_dir: shotsDir, shots: [], hashes: {}, console_errors: {}, notes: [] };

  for (const p of [withPath, withoutPath]) if (!fs.existsSync(p)) throw new Error("artifact not found: " + p);
  fs.mkdirSync(shotsDir, { recursive: true });
  const hashStart = { with: sha256(fs.readFileSync(withPath)), without: sha256(fs.readFileSync(withoutPath)) };
  receipt.hashes.at_start = { with: short(hashStart.with), without: short(hashStart.without) };
  // The stub was frozen before the builder lane's parallel rebuild could land; the
  // previews under test were cut from it. If that frozen file changed, this gate
  // measured something else than the plan says.
  const frozenPath = path.join(ARCH, "ir2ui_stub_artifact.html");
  const frozenNow = fs.existsSync(frozenPath) ? sha256(fs.readFileSync(frozenPath)) : "missing";
  R.ok("frozen_stub_sha_unchanged_since_freeze", frozenNow === FROZEN_STUB_SHA, { file: frozenPath, now: short(frozenNow), frozen: short(FROZEN_STUB_SHA) });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const fileUrl = (p) => "file:///" + p.split(path.sep).join("/");
  const consoleErrors = [];

  const newPage = async (w, h) => {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => consoleErrors.push("pageerror: " + String(e && e.message).slice(0, 200)));
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push("console: " + String(m.text()).slice(0, 200)); });
    return page;
  };
  const openRadar = async (page) => {
    await page.waitForFunction("() => !!window.DATA", null, { timeout: 240000 });
    await page.waitForFunction("() => !!(window.SatMapsNewListings)", null, { timeout: 240000 });
    await page.evaluate(() => {
      const b = document.querySelector('.viewmodes button[data-view="radar"]');
      if (b) b.click();
    });
    // the render is synchronous inside that click: return while the arrival pulse
    // (700 ms) is still on screen so the caller can measure it
    await page.waitForFunction("() => { const s = document.getElementById('nl-strip'); return !!(s && s.querySelector('.nl-row')); }", null, { timeout: 60000 });
  };
  const pngSize = (file) => {
    const b = fs.readFileSync(file);
    if (b.slice(0, 8).toString("hex") !== "89504e470d0a1a0a" || b.readUInt32BE(12) !== 0x49484452) return null;
    return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
  };
  const shot = async (page, name, expectW, expectH) => {
    if (!wantShots) return null;
    // re-hash the artifacts right before every capture: a mid-run rebuild must not
    // silently swap the file under the gate.
    const h = { with: sha256(fs.readFileSync(withPath)), without: sha256(fs.readFileSync(withoutPath)) };
    if (h.with !== hashStart.with || h.without !== hashStart.without) {
      R.ok("artifact_hash_stable_before_" + name, false, { now: { with: short(h.with), without: short(h.without) }, at_start: { with: short(hashStart.with), without: short(hashStart.without) } });
    }
    const p = path.join(shotsDir, name);
    await page.screenshot({ path: p });
    const buf = fs.readFileSync(p);
    const size = pngSize(p);
    if (expectW && expectH) {
      R.ok("screenshot_matches_pinned_viewport_" + name, !!size && size.w === expectW && size.h === expectH, { file: p, got: size, want: { w: expectW, h: expectH } });
    }
    receipt.shots.push({ file: p, bytes: buf.length, sha256: short(sha256(buf)), size });
    return p;
  };
  // A real DOM verdict that the frame actually shows the strip: whatever sits at the
  // strip's own centre (and at its lamp row) must be inside the strip.
  const visibleInFrame = async (page, hostId, label) => {
    const res = await page.evaluate((id) => {
      const host = document.getElementById(id);
      if (!host) return { ok: false, why: "host missing" };
      const r = host.getBoundingClientRect();
      if (r.width < 50 || r.height < 30) return { ok: false, why: "host has no box", rect: [r.width, r.height] };
      // sample inside the strip's body (below the app's sticky header, above its
      // bottom edge): every sampled point must resolve to an element inside the strip
      const pts = [[r.left + 30, r.top + r.height * 0.5], [r.left + r.width / 2, r.top + r.height * 0.6], [r.left + r.width - 30, r.top + r.height * 0.9]];
      const hits = pts.map((p) => {
        if (p[1] < 0 || p[1] > window.innerHeight) return "offscreen";
        const el = document.elementFromPoint(p[0], p[1]);
        return el ? (host.contains(el) ? "on-strip" : "covered-by:" + (el.className || el.tagName)) : "nothing";
      });
      return {
        ok: hits.every((h) => h === "on-strip") && r.bottom <= window.innerHeight + 1 && r.top >= -1,
        hits, rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
        viewport_h: window.innerHeight,
      };
    }, hostId);
    R.ok("strip_visible_in_frame_" + label, res.ok, res);
    return res;
  };

  // =========================================================================
  // RUN 1 — WITH payload.ipoRadar
  // =========================================================================
  const page = await newPage(1440, 900);
  await page.goto(fileUrl(withPath), { waitUntil: "load", timeout: 300000 });
  await openRadar(page);

  // the arrival pulse, measured inside its own 700 ms window, then its one-shot exit
  const pulseFresh = await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll("#nl-strip .nl-new-pulse"));
    if (!els.length) return null;
    const el = els[0];
    const cs = getComputedStyle(el);
    return {
      nodes: els.length,
      name: cs.animationName, duration: cs.animationDuration,
      iterations: cs.animationIterationCount, timing: cs.animationTimingFunction,
      on_new_row: el.parentElement ? el.parentElement.getAttribute("data-newarrival") : null,
      newmark: !!el.querySelector(".nl-newmark"),
    };
  });
  R.ok("arrival_pulse_fires_on_the_first_render", !!pulseFresh && pulseFresh.nodes === 2 && pulseFresh.name === "nl-arrive" && pulseFresh.iterations === "1" && pulseFresh.newmark, pulseFresh);
  await page.waitForTimeout(2500);
  const pulseState = await page.evaluate(() => {
    const visible = document.querySelector("#nl-strip .nl-lane-panel:not([hidden]) .nl-new-pulse");
    const hidden = Array.from(document.querySelectorAll("#nl-strip .nl-lane-panel[hidden] .nl-new-pulse")).length;
    return { visible_pulses: visible ? 1 : 0, hidden_lane_pulses: hidden };
  });
  R.ok("arrival_pulse_leaves_after_one_run_in_the_visible_lane", pulseState.visible_pulses === 0, pulseState);
  // reveal the other lane: its arrival pulse plays there ONCE and then leaves too
  await page.evaluate(() => {
    const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "sme");
    if (b) b.click();
  });
  await page.waitForTimeout(1300);
  const afterReveal = await page.evaluate(() => ({
    pulses: document.querySelectorAll("#nl-strip .nl-new-pulse").length,
    new_marks: document.querySelectorAll("#nl-strip .nl-newmark").length,
  }));
  R.ok("hidden_lane_arrival_pulse_finishes_when_first_revealed", afterReveal.pulses === 0 && afterReveal.new_marks === 2, { ...pulseState, ...afterReveal });
  await page.evaluate(() => {
    const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "mainboard");
    if (b) b.click();
  });

  const withTextHas = await page.evaluate(() => {
    const host = document.getElementById("nl-strip");
    return { host_exists: !!host, rows: document.querySelectorAll("#nl-strip .nl-row").length, all_rows: document.querySelectorAll(".nl-row").length };
  });
  R.ok("strip_present_with_iporadar", withTextHas.host_exists && withTextHas.rows >= 1 && withTextHas.all_rows >= 4, withTextHas);

  // default lane + lane counts + rows per lane
  const laneState = await page.evaluate(() => {
    const btns = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn"));
    const panels = Array.from(document.querySelectorAll("#nl-strip .nl-lane-panel"));
    return {
      btn_lanes: btns.map((b) => ({ lane: b.getAttribute("data-lane"), selected: b.getAttribute("aria-selected"), text: b.textContent.trim(), count: (b.querySelector(".nl-lane-n") || {}).textContent })),
      panels: panels.map((p) => ({ lane: p.getAttribute("data-lane"), hidden: p.hasAttribute("hidden"), rows: p.querySelectorAll(".nl-row").length })),
    };
  });
  R.ok("default_lane_is_mainboard", laneState.btn_lanes.length === 2 && laneState.btn_lanes[0].lane === "mainboard" && laneState.btn_lanes[0].selected === "true" && laneState.btn_lanes[1].selected === "false", laneState.btn_lanes);
  R.ok("lane_counts_from_payload_count_field", laneState.btn_lanes[0].count === "4" && laneState.btn_lanes[1].count === "2", laneState.btn_lanes.map((b) => b.lane + "=" + b.count));
  R.ok("rows_per_lane_le_3", laneState.panels.every((p) => p.rows <= 3) && laneState.panels.length === 2, laneState.panels);
  R.ok("lane_count_may_exceed_rows", laneState.btn_lanes[0].count !== String(laneState.panels[0].rows), { count: laneState.btn_lanes[0].count, rows: laneState.panels[0].rows });
  R.ok("two_separate_lanes_no_mixed_list", laneState.panels.length === 2 && laneState.panels.every((p, i) => p.lane === laneState.btn_lanes[i].lane), laneState.panels);

  // lamp text on every row + never green + never colour-only
  const lamp = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#nl-strip .nl-row"));
    return rows.map((r) => {
      const l = r.querySelector(".nl-lamp");
      const txt = l ? l.querySelector(".nl-lamp-text") : null;
      const mark = l ? l.querySelector(".nl-lamp-mark") : null;
      return {
        sym: r.getAttribute("data-sym"), tone: l ? l.getAttribute("data-lamp") : null,
        text: txt ? txt.textContent.trim() : null,
        mark: mark ? mark.textContent.trim() : null,
        mark_aria_hidden: mark ? mark.getAttribute("aria-hidden") : null,
      };
    });
  });
  R.ok("every_row_has_lamp_text", lamp.length >= 4 && lamp.every((l) => l.text && l.text.trim().length > 0 && l.text !== "—"), lamp);
  R.ok("lamp_text_names_the_state", lamp.every((l) => ["Ready", "forming", "unsafe"].indexOf(l.text) >= 0), lamp.map((l) => l.text));
  R.ok("lamp_is_text_plus_marker", lamp.every((l) => l.mark && l.mark.length > 0), lamp.map((l) => ({ sym: l.sym, mark: l.mark })));
  R.ok("no_green_faked_while_ready_disabled", lamp.filter((l) => l.tone === "green").length === 0, { tones: lamp.map((l) => l.tone), readyEnabled: false });

  // nulls: literal `unavailable` for vsNiftyPct, `—` + reason elsewhere
  const nulls = await page.evaluate(() => {
    const rowOf = (sym) => Array.from(document.querySelectorAll("#nl-strip .nl-row")).find((r) => r.getAttribute("data-sym") === sym);
    const cellByLabel = (row, label) => {
      if (!row) return null;
      const c = Array.from(row.querySelectorAll(".nl-cell")).find((x) => {
        const k = x.querySelector(".nl-k");
        return k && k.textContent.trim() === label;
      });
      if (!c) return null;
      const v = c.querySelector(".nl-v"), rs = c.querySelector(".nl-reason");
      return { v: v ? v.textContent.trim() : null, reason: rs ? rs.textContent.trim() : null };
    };
    return {
      sme_vsnifty: cellByLabel(rowOf("SMETECH"), "vs Nifty"),
      glasswall_turnover: cellByLabel(rowOf("GLASSWALL"), "turnover observed 3d"),
      glasswall_sfc: cellByLabel(rowOf("GLASSWALL"), "since first close"),
      kanohar_turnover: cellByLabel(rowOf("KANOHAR"), "turnover observed 3d"),
      any_zero_value: Array.from(document.querySelectorAll("#nl-strip .nl-v")).map((e) => e.textContent.trim()).filter((t) => /^(0|0\.0|0\.0%|₹0\.0 Cr|\+0\.0%)$/.test(t)),
      label_set: Array.from(document.querySelectorAll("#nl-strip .nl-row")).slice(0, 1).map((r) => Array.from(r.querySelectorAll(".nl-rowsum .nl-k, .nl-r2 .nl-k")).map((k) => k.textContent.trim())),
    };
  });
  R.ok("null_vsnifty_prints_unavailable", !!nulls.sme_vsnifty && nulls.sme_vsnifty.v === "unavailable", nulls.sme_vsnifty);
  R.ok("unavailable_carries_a_reason_in_words", !!nulls.sme_vsnifty && !!nulls.sme_vsnifty.reason && nulls.sme_vsnifty.reason.length > 5, nulls.sme_vsnifty);
  R.ok("null_never_prints_zero", nulls.any_zero_value.length === 0, nulls.any_zero_value);
  R.ok("null_turnover_prints_dash_with_reason", !!nulls.glasswall_turnover && nulls.glasswall_turnover.v === "—" && !!nulls.glasswall_turnover.reason, nulls.glasswall_turnover);
  R.ok("row_labels_use_the_contract_names", JSON.stringify(nulls.label_set[0]) === JSON.stringify(["since first close", "vs Nifty", "turnover observed 3d", "why here", "why not Ready"]), nulls.label_set);
  R.ok("measured_turnover_prints_crore_value", !!nulls.kanohar_turnover && /^₹41\.7 Cr$/.test(String(nulls.kanohar_turnover.v)), nulls.kanohar_turnover);

  // microchart: empty array => text, never a zero-candle chart
  const micro = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#nl-strip .nl-row"));
    return rows.map((r) => ({
      sym: r.getAttribute("data-sym"),
      spark: r.querySelectorAll(".nl-spark").length,
      bodies: r.querySelectorAll(".nl-spark .nl-body").length,
      none: (r.querySelector(".nl-micro-none") || {}).textContent || null,
    }));
  });
  const gw = micro.find((m) => m.sym === "GLASSWALL");
  R.ok("empty_microchart_renders_text", !!gw && gw.spark === 0 && gw.none === "no price data yet", gw);
  R.ok("microchart_has_candles_when_present", micro.filter((m) => m.none === null).every((m) => m.spark === 1 && m.bodies >= 2), micro);

  // pattern pill + near miss clause
  const pat = await page.evaluate(() => {
    const row = Array.from(document.querySelectorAll("#nl-strip .nl-row")).find((r) => r.getAttribute("data-sym") === "KANOHAR");
    return {
      pill: row ? (row.querySelector(".nl-pill") || {}).textContent : null,
      near: row ? (row.querySelector(".nl-nearemiss") || {}).textContent : null,
      near_pill_class: row ? !!row.querySelector(".nl-pill-nearmiss") : false,
      why: row ? (row.querySelector(".nl-why") || {}).textContent : null,
      whyNot: row ? (row.querySelector(".nl-whynot") || {}).textContent : null,
    };
  });
  R.ok("near_miss_pill_shows_the_failed_clause", !!pat.near && pat.near.indexOf("near miss:") === 0 && pat.near.indexOf("third range 4.1%") > 0 && pat.near_pill_class, pat);
  R.ok("why_here_and_why_not_ready_inline", !!pat.why && pat.why.indexOf("why here") >= 0 && !!pat.whyNot && pat.whyNot.indexOf("why not Ready") >= 0, { why: pat.why, whyNot: pat.whyNot });

  // age bar: static width, no animation/transition, ratio from ageSessions/windowSessions
  const agebar = await page.evaluate(() => {
    const row = Array.from(document.querySelectorAll("#nl-strip .nl-row")).find((r) => r.getAttribute("data-sym") === "KANOHAR");
    const bar = row.querySelector(".nl-agebar"), fill = row.querySelector(".nl-agebar-fill");
    const cs = getComputedStyle(fill);
    const bw = bar.getBoundingClientRect().width, fw = fill.getBoundingClientRect().width;
    return {
      bar_w: bw, fill_w: fw, expected: ((bw - 2) * (5 / 15)),
      animation: cs.animationName, transition: cs.transitionDuration, aria: bar.getAttribute("aria-label"),
    };
  });
  R.ok("age_bar_is_static_no_animation", agebar.animation === "none" && agebar.transition === "0s", { animation: agebar.animation, transition: agebar.transition });
  R.ok("age_bar_width_matches_agesessions_over_windowsessions", Math.abs(agebar.fill_w - agebar.expected) <= 2, agebar);

  // Part K isolation + caps from the old source
  const partK = await page.evaluate(() => {
    const fz = window.SatMapsFZ;
    const rows = window.DATA.rows || [];
    const before = JSON.parse(JSON.stringify(fz.rules.cap));
    const perRegime = { BULL: fz.fzZone(rows, "BULL", {}).cap, CHOP: fz.fzZone(rows, "CHOP", {}).cap, BEAR: fz.fzZone(rows, "BEAR", {}).cap };
    const saved = window.DATA.ipoRadar;
    delete window.DATA.ipoRadar;
    const afterDelete = { BULL: fz.fzZone(rows, "BULL", {}).cap, CHOP: fz.fzZone(rows, "CHOP", {}).cap, BEAR: fz.fzZone(rows, "BEAR", {}).cap };
    window.DATA.ipoRadar = saved;
    const strip = document.getElementById("nl-strip");
    const fzEl = document.getElementById("fz-zone");
    const nlSyms = Array.from(document.querySelectorAll(".nl-row")).map((r) => r.getAttribute("data-sym"));
    const cardSyms = Array.from(document.querySelectorAll(".fz-card")).map((c) => c.getAttribute("data-sym"));
    return {
      rules_cap: before, per_regime: perRegime, after_delete: afterDelete,
      head_cap: (document.querySelector("#fz-zone .fz-head-cap") || {}).textContent || null,
      cards: cardSyms.length, cardSyms: cardSyms.slice(0, 8),
      strip_inside_zone: document.querySelectorAll(".fz-zone .nl-strip, .fz-card .nl-row, #fz-zone .nl-row, #fz-zone-s1 .nl-row").length,
      sym_overlap: nlSyms.filter((s) => cardSyms.indexOf(s) >= 0),
      strip_before_zone: !!(strip && fzEl && (strip.compareDocumentPosition(fzEl) & Node.DOCUMENT_POSITION_FOLLOWING)),
      nl_parent: strip ? (strip.parentElement || {}).id : null,
      regime: window.DATA.regime ? window.DATA.regime.regime : null,
    };
  });
  R.eq("caps_8_5_3_unchanged_old_source", partK.rules_cap, { BULL: 8, CHOP: 5, BEAR: 3 }, "SatMapsFZ.rules.cap");
  R.eq("fzZone_cap_per_regime", partK.per_regime, { BULL: 8, CHOP: 5, BEAR: 3 }, "fzZone(rows, regime, {})");
  R.eq("cap_does_not_read_ipoRadar", partK.after_delete, partK.per_regime, "cap identical with DATA.ipoRadar deleted");
  R.ok("plan_cards_within_regime_cap", partK.cards <= (partK.per_regime[partK.regime] || 8), { cards: partK.cards, regime: partK.regime, head_cap: partK.head_cap });
  R.ok("no_strip_or_lane_row_inside_part_k", partK.strip_inside_zone === 0 && partK.sym_overlap.length === 0, partK);
  R.ok("strip_sits_above_the_plan_cards", partK.strip_before_zone && partK.nl_parent === "radarwrap", { strip_before_zone: partK.strip_before_zone, nl_parent: partK.nl_parent });

  // row click => chart workspace + evidence panel (blockingReason first, rungs with clauses)
  const clickRes = await page.evaluate(() => {
    const row = Array.from(document.querySelectorAll("#nl-strip .nl-row")).find((r) => r.getAttribute("data-sym") === "KANOHAR");
    const ev = row.querySelector(".nl-evidence");   // row-scoped: the Tonight host carries its own copy
    const sum = row.querySelector(".nl-rowsum");
    const before = ev ? ev.hasAttribute("hidden") : null;
    const ariaBefore = sum.getAttribute("aria-expanded");
    sum.click();
    const dlg = document.getElementById("chart-workspace");
    const blocking = ev ? (ev.querySelector(".nl-ev-blocking") || {}).textContent : null;
    const rungs = ev ? Array.from(ev.querySelectorAll(".nl-rung")).map((li) => ({
      cls: li.className,
      mark: (li.querySelector(".nl-rung-mark") || {}).textContent,
      name: (li.querySelector(".nl-rung-name") || {}).textContent,
      clause: (li.querySelector(".nl-rung-clause") || {}).textContent,
      value: (li.querySelector(".nl-rung-val") || {}).textContent,
    })) : [];
    return {
      ev_hidden_before: before,
      aria_before: ariaBefore,
      ev_hidden_after: ev ? ev.hasAttribute("hidden") : null,
      aria_expanded: sum.getAttribute("aria-expanded"),
      workspace_open: !!(dlg && (dlg.hasAttribute("open") || dlg.open)),
      workspace_sym: (document.getElementById("cw-sym") || {}).textContent || null,
      blocking,
      rung_count: rungs.length,
      rungs,
      expected_stages: 7,
      duplicate_ids: (function () {
        const seen = {}, dups = [];
        document.querySelectorAll("#nl-strip [id], #nl-strip-s1 [id]").forEach((el) => {
          const id = el.id;
          if (seen[id]) dups.push(id); else seen[id] = 1;
        });
        return dups;
      })(),
    };
  });
  R.ok("row_click_opens_the_chart_workspace", clickRes.workspace_open, clickRes);
  R.ok("row_click_reveals_the_evidence_panel", clickRes.ev_hidden_before === true && clickRes.ev_hidden_after === false && clickRes.aria_before === "false" && clickRes.aria_expanded === "true", clickRes);
  R.ok("evidence_leads_with_the_blocking_reason", clickRes.blocking === "no controlled entry yet", clickRes.blocking);
  R.ok("evidence_renders_every_stage_as_a_rung", clickRes.rung_count === clickRes.expected_stages && clickRes.rungs.every((r) => /pass|fail/.test(r.mark) && r.clause && r.clause.length > 3), clickRes.rungs);
  R.ok("evidence_marks_pass_or_fail_with_text", clickRes.rungs.filter((r) => /nl-pass/.test(r.cls) && r.mark.indexOf("pass") >= 0).length === 3 && clickRes.rungs.filter((r) => /nl-fail/.test(r.cls) && r.mark.indexOf("fail") >= 0).length === 4, clickRes.rungs.map((r) => r.mark));
  R.ok("evidence_shows_the_failed_clause_text", clickRes.rungs.some((r) => r.clause.indexOf("each of the last 3 ranges") >= 0), clickRes.rungs[2]);
  R.ok("no_duplicate_element_ids_across_the_two_hosts", clickRes.duplicate_ids.length === 0, clickRes.duplicate_ids);

  // =========================================================================
  // viewport-pinned pixel/DOM audits + screenshots
  // =========================================================================
  const viewports = [[1440, 900], [1258, 622]];
  for (const [w, h] of viewports) {
    const cdp = await page.context().newCDPSession(page);
    // the CDP override pins the layout viewport (the gate's rule); the context
    // viewport is set to the same size so the captured frame matches it pixel for pixel.
    await page.setViewportSize({ width: w, height: h });
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
    await page.waitForTimeout(400);
    const vp = await page.evaluate(() => ({ iw: window.innerWidth, ih: window.innerHeight, cw: document.documentElement.clientWidth }));
    R.ok("viewport_pinned_" + w + "x" + h, vp.iw === w && vp.ih === h && vp.cw === w, vp);

    const audit = await page.evaluate((helpers) => {
      eval(helpers);
      const strip = document.getElementById("nl-strip");
      if (!strip) return { missing: true };
      const sr = strip.getBoundingClientRect();
      const out = { strip: { w: sr.width, h: sr.height }, overflow: [], clipped: [], collisions: [], contrast: [] };
      Array.from(strip.querySelectorAll("*")).forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) return;
        if (r.left < sr.left - 0.5 || r.right > sr.right + 0.5 || r.top < sr.top - 0.5 || r.bottom > sr.bottom + 0.5) {
          out.overflow.push({ cls: el.className && el.className.baseVal !== undefined ? el.className.baseVal : String(el.className), rect: [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)] });
        }
        if (el.children.length === 0 && el.textContent && el.textContent.trim() && el.scrollWidth > el.clientWidth + 1) {
          out.clipped.push({ cls: String(el.className), scrollW: el.scrollWidth, clientW: el.clientWidth, text: el.textContent.trim().slice(0, 40) });
        }
      });
      out.scroll = { scrollW: strip.scrollWidth, clientW: strip.clientWidth };
      // label/value collisions inside each summary row (every new label is audited)
      Array.from(strip.querySelectorAll(".nl-rowsum, .nl-r2, .nl-ev-line")).forEach((box) => {
        const kids = Array.from(box.children).filter((k) => k.getBoundingClientRect().width > 0);
        const rects = kids.map((k) => ({ k, r: k.getBoundingClientRect() }));
        for (let i = 0; i < rects.length; i++) {
          for (let j = i + 1; j < rects.length; j++) {
            const area = _rectsOverlap(rects[i].r, rects[j].r);
            if (area > 0) out.collisions.push({ a: String(rects[i].k.className), b: String(rects[j].k.className), area });
          }
        }
      });
      Array.from(strip.querySelectorAll(".nl-lamp")).forEach((l) => {
        const cs = getComputedStyle(l.querySelector(".nl-lamp-text") || l);
        const fg = _parseColour(cs.color);
        const bg = _bgOf(l);
        out.contrast.push({ tone: l.getAttribute("data-lamp"), fg: cs.color, bg: "rgb(" + bg.join(",") + ")", ratio: +_contrast(fg.rgb, bg).toFixed(2) });
      });
      return out;
    }, IN_PAGE_HELPERS);
    R.ok("strip_no_overflow_" + w + "x" + h, !audit.missing && audit.overflow.length === 0 && audit.scroll.scrollW <= audit.scroll.clientW + 1, audit);
    R.ok("strip_no_text_collision_" + w + "x" + h, !audit.missing && audit.collisions.length === 0, audit.collisions);
    R.ok("strip_no_clipped_text_" + w + "x" + h, !audit.missing && audit.clipped.length === 0, audit.clipped);
    R.ok("lamp_text_contrast_ge_4_5_" + w + "x" + h, !audit.missing && audit.contrast.every((c) => c.ratio >= 4.5), audit.contrast);

    // ---- shots: mainboard lane (clean strip, nothing covering it) ----
    await page.evaluate(() => {
      // collapse any open evidence panel (its rowsum click also opens the chart
      // dialog — closed right after) so the lane shot shows the compact strip
      document.querySelectorAll("#nl-strip .nl-evidence:not([hidden])").forEach((ev) => {
        const row = ev.closest(".nl-row");
        if (row) row.querySelector(".nl-rowsum").click();
      });
    });
    await page.evaluate(() => { try { if (typeof window.closeChartWorkspace === "function") window.closeChartWorkspace(); } catch (e) {} });
    await page.evaluate(() => {
      const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "mainboard");
      if (b) b.click();
      const s = document.getElementById("nl-strip");
      if (s) window.scrollTo(0, s.getBoundingClientRect().top + window.scrollY - 60);
    });
    await page.waitForTimeout(350);
    await visibleInFrame(page, "nl-strip", "main_" + w + "x" + h);
    await shot(page, "nl_strip_main_" + w + "x" + h + ".png", w, h);

    // ---- shots: SME lane (one click away) ----
    await page.evaluate(() => {
      const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "sme");
      if (b) b.click();
    });
    await page.waitForTimeout(300);
    const smeVisible = await page.evaluate(() => {
      const p = document.querySelector('#nl-strip .nl-lane-panel[data-lane="sme"]');
      const m = document.querySelector('#nl-strip .nl-lane-panel[data-lane="mainboard"]');
      return { sme_hidden: p ? p.hasAttribute("hidden") : null, main_hidden: m ? m.hasAttribute("hidden") : null, sme_rows: p ? p.querySelectorAll(".nl-row").length : -1 };
    });
    R.ok("sme_lane_one_click_away_" + w + "x" + h, smeVisible.sme_hidden === false && smeVisible.main_hidden === true && smeVisible.sme_rows === 2, smeVisible);
    await visibleInFrame(page, "nl-strip", "sme_" + w + "x" + h);
    await shot(page, "nl_strip_sme_" + w + "x" + h + ".png", w, h);

    // ---- shots: a row expanded (why here / why not Ready + evidence rungs) ----
    await page.evaluate(() => {
      const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "mainboard");
      if (b) b.click();
      const row = Array.from(document.querySelectorAll('#nl-strip .nl-lane-panel[data-lane="mainboard"] .nl-row')).find((r) => r.getAttribute("data-sym") === "KANOHAR");
      if (row) {
        const ev = row.querySelector(".nl-evidence");
        if (ev && ev.hasAttribute("hidden")) row.querySelector(".nl-rowsum").click();
      }
    });
    await page.waitForTimeout(300);
    await page.evaluate(() => { try { if (typeof window.closeChartWorkspace === "function") window.closeChartWorkspace(); } catch (e) {} });
    await page.waitForTimeout(300);
    await page.evaluate(() => {
      const s = document.getElementById("nl-strip");
      if (s) window.scrollTo(0, s.getBoundingClientRect().top + window.scrollY - 60);
    });
    const evState = await page.evaluate(() => {
      const row = Array.from(document.querySelectorAll('#nl-strip .nl-lane-panel[data-lane="mainboard"] .nl-row')).find((r) => r.getAttribute("data-sym") === "KANOHAR");
      if (!row) return { ok: false, why: "row missing" };
      const ev = row.querySelector(".nl-evidence");
      const r = ev.getBoundingClientRect();
      const y = Math.max(2, Math.min(r.top + 12, window.innerHeight - 2));
      const el = r.height > 8 && y > 0 ? document.elementFromPoint(r.left + Math.min(80, r.width / 2), y) : null;
      return {
        ok: !ev.hasAttribute("hidden") && r.height > 10 && !!el && ev.contains(el),
        hidden: ev.hasAttribute("hidden"), height: Math.round(r.height),
        at_point: el ? (ev.contains(el) ? "in-evidence" : String(el.className || el.tagName)) : "nothing",
        why_text: (row.querySelector(".nl-whynot") || {}).textContent || null,
      };
    });
    R.ok("evidence_panel_open_in_the_expanded_shot_" + w + "x" + h, evState.ok, evState);
    await shot(page, "nl_strip_expanded_" + w + "x" + h + ".png", w, h);
    if (wantShots && w === 1440) {
      const el = await page.$("#nl-strip");
      if (el) {
        const elPath = path.join(shotsDir, "nl_strip_el_expanded_1440x900.png");
        await el.screenshot({ path: elPath });
        const b = fs.readFileSync(elPath);
        receipt.shots.push({ file: elPath, bytes: b.length, sha256: short(sha256(b)), size: pngSize(elPath) });
      }
    }
    // back to mainboard for the next viewport
    await page.evaluate(() => {
      const b = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((x) => x.getAttribute("data-lane") === "mainboard");
      if (b) b.click();
    });
  }

  // arrival pulse: one-shot, never repeats on re-render, NEW marker stays
  await page.waitForTimeout(1200);
  const pulse = await page.evaluate(() => {
    const view = document.querySelector('.viewmodes button[data-view="radar"]');
    const before = document.querySelectorAll("#nl-strip .nl-new-pulse").length;
    if (view) view.click(); // re-render: the pulse must NOT run again
    return {
      pulse_before_rerender: before,
      pulse_after_rerender: document.querySelectorAll("#nl-strip .nl-new-pulse").length,
      new_rows: document.querySelectorAll('#nl-strip .nl-row[data-newarrival="1"]').length,
      new_marks: document.querySelectorAll("#nl-strip .nl-newmark").length,
      new_mark_text: (document.querySelector("#nl-strip .nl-newmark") || {}).textContent || null,
    };
  });
  await page.waitForTimeout(1200);
  const pulse2 = await page.evaluate(() => document.querySelectorAll("#nl-strip .nl-new-pulse").length);
  R.ok("arrival_pulse_runs_once_then_leaves", pulse.pulse_before_rerender === 0 && pulse.pulse_after_rerender === 0 && pulse2 === 0, { ...pulse, after_wait: pulse2 });
  R.ok("arrival_stays_visible_as_a_static_marker", pulse.new_rows === 2 && pulse.new_marks === 2 && pulse.new_mark_text === "NEW", pulse);

  // empty lane: says so in words, never substitutes another name
  const emptyLane = await page.evaluate(() => {
    window.__nlSavedSme = JSON.parse(JSON.stringify(window.DATA.ipoRadar.lanes.sme));
    window.DATA.ipoRadar.lanes.sme.rows = [];
    window.DATA.ipoRadar.lanes.sme.count = 0;
    const view = document.querySelector('.viewmodes button[data-view="radar"]');
    if (view) view.click();
    return { saved_rows: window.__nlSavedSme.rows.length };
  });
  await page.waitForTimeout(800);
  let emptyRes = await page.evaluate(() => {
    const e = document.querySelector('#nl-strip .nl-empty[data-nl-empty-lane="sme"]');
    const p = document.querySelector('#nl-strip .nl-lane-panel[data-lane="sme"]');
    return { found: !!e, text: e ? e.textContent.trim() : null, rows_in_empty_lane: p ? p.querySelectorAll(".nl-row").length : -1 };
  });
  if (!emptyRes.found) {
    await page.evaluate(() => { if (window.SatMapsNewListings) window.SatMapsNewListings.render("nl-strip"); });
    await page.waitForTimeout(300);
    emptyRes = await page.evaluate(() => {
      const e = document.querySelector('#nl-strip .nl-empty[data-nl-empty-lane="sme"]');
      const p = document.querySelector('#nl-strip .nl-lane-panel[data-lane="sme"]');
      return { found: !!e, text: e ? e.textContent.trim() : null, rows_in_empty_lane: p ? p.querySelectorAll(".nl-row").length : -1 };
    });
  }
  R.ok("empty_lane_says_so_and_substitutes_nothing", emptyRes.found && /^no sound setup among fresh sme listings yet$/.test(String(emptyRes.text)) && emptyRes.rows_in_empty_lane === 0, emptyRes);

  // restore the SME lane (the mutation above is probe-local) before the Tonight checks
  await page.evaluate(() => {
    if (window.__nlSavedSme) window.DATA.ipoRadar.lanes.sme = window.__nlSavedSme;
    const view = document.querySelector('.viewmodes button[data-view="radar"]');
    if (view) view.click();
  });
  await page.waitForTimeout(900);
  const restored = await page.evaluate(() => ({
    sme_rows: document.querySelectorAll('#nl-strip .nl-lane-panel[data-lane="sme"] .nl-row').length,
    main_rows: document.querySelectorAll('#nl-strip .nl-lane-panel[data-lane="mainboard"] .nl-row').length,
  }));
  R.ok("sme_lane_restored_after_the_empty_lane_check", restored.sme_rows === 2 && restored.main_rows === 3, restored);

  // beginner Tonight hosts the Part K cards too => the strip must be there as well
  const beginner = await page.evaluate(async () => {
    const b1 = document.getElementById("btn-mode-beginner");
    if (b1) b1.click();
    const s1 = document.querySelector('.step-btn[data-step="s1"]');
    if (s1) s1.click();
    return true;
  });
  await page.waitForTimeout(2500);
  const beginnerRes = await page.evaluate(() => {
    const host = document.getElementById("nl-strip-s1");
    const fz = document.getElementById("fz-zone-s1");
    return {
      host: !!host,
      rows: host ? host.querySelectorAll(".nl-row").length : 0,
      lanes: host ? host.querySelectorAll(".nl-lane-btn").length : 0,
      lamp_texts: host ? Array.from(host.querySelectorAll(".nl-lamp-text")).map((e) => e.textContent.trim()) : [],
      above: !!(host && fz && (host.compareDocumentPosition(fz) & Node.DOCUMENT_POSITION_FOLLOWING)),
      inside_cards: document.querySelectorAll("#nl-strip-s1 .nl-row .fz-card, #fz-zone-s1 .nl-strip").length,
    };
  });
  R.ok("beginner_tonight_hosts_the_strip_above_the_cards", beginnerRes.host && beginnerRes.rows >= 4 && beginnerRes.lanes === 2 && beginnerRes.above && beginnerRes.inside_cards === 0, beginnerRes);
  R.ok("beginner_rows_keep_lamp_text", beginnerRes.lamp_texts.length >= 4 && beginnerRes.lamp_texts.every((t) => t.length > 0), beginnerRes.lamp_texts);
  if (wantShots) {
    // back to the wide viewport for the Tonight capture
    const cdpB = await page.context().newCDPSession(page);
    await page.setViewportSize({ width: 1440, height: 900 });
    await cdpB.send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
    await page.waitForTimeout(300);
    await page.evaluate(() => {
      const s = document.getElementById("nl-strip-s1");
      if (s) window.scrollTo(0, s.getBoundingClientRect().top + window.scrollY - 60);
    });
    await page.waitForTimeout(300);
    await visibleInFrame(page, "nl-strip-s1", "beginner_1440x900");
    await shot(page, "nl_strip_beginner_1440x900.png", 1440, 900);
  }

  receipt.console_errors.with = consoleErrors.length;
  R.ok("no_console_or_page_errors_with_payload", consoleErrors.length === 0, consoleErrors.slice(0, 6));
  R.ok("artifact_hash_stable_during_with_run", sha256(fs.readFileSync(withPath)) === hashStart.with, { at_start: short(hashStart.with) });
  await page.context().close();

  // =========================================================================
  // RUN 2 — WITHOUT payload.ipoRadar (the strip must be gone; console clean)
  // =========================================================================
  const errorsBeforeWithout = consoleErrors.length;
  const page2 = await newPage(1440, 900);
  await page2.goto(fileUrl(withoutPath), { waitUntil: "load", timeout: 300000 });
  await page2.waitForFunction("() => !!window.DATA", null, { timeout: 240000 });
  // emulate the shipped shell node so the absence path is exercised for real
  const emulated = await page2.evaluate(() => {
    document.body.insertAdjacentHTML("beforeend", '<div class="nl-strip" id="nl-strip" hidden></div>');
    return document.querySelectorAll(".nl-strip").length;
  });
  await page2.evaluate(() => {
    const b = document.querySelector('.viewmodes button[data-view="radar"]');
    if (b) b.click();
  });
  await page2.waitForTimeout(2500);
  const absent = await page2.evaluate(() => ({
    strips: document.querySelectorAll(".nl-strip").length,
    rows: document.querySelectorAll(".nl-row").length,
    lane_buttons: document.querySelectorAll(".nl-lane-btn").length,
    caption: document.querySelectorAll(".nl-cap").length,
    empty: document.querySelectorAll(".nl-empty").length,
    evidence: document.querySelectorAll(".nl-evidence").length,
    any_nl_class: document.querySelectorAll('[class*="nl-"]').length,
    fz_cards: document.querySelectorAll(".fz-card").length,
    host_in_document: !!document.getElementById("nl-strip"),
  }));
  R.ok("shell_host_emulated_before_absence_run", emulated === 1, { emulated_nodes: emulated });
  R.ok("strip_absent_without_iporadar", absent.strips === 0 && absent.rows === 0 && absent.lane_buttons === 0 && absent.caption === 0 && absent.empty === 0 && absent.evidence === 0 && absent.any_nl_class === 0 && absent.host_in_document === false, absent);
  R.ok("part_k_still_renders_without_the_strip", absent.fz_cards > 0, { fz_cards: absent.fz_cards });
  receipt.console_errors.without = consoleErrors.length - errorsBeforeWithout;
  R.ok("no_console_or_page_errors_without_payload", (consoleErrors.length - errorsBeforeWithout) === 0, consoleErrors.slice(errorsBeforeWithout, errorsBeforeWithout + 6));
  if (wantShots) {
    await page2.evaluate(() => {
      const w = document.getElementById("radarwrap");
      if (w) window.scrollTo(0, w.getBoundingClientRect().top + window.scrollY - 60);
    });
    await page2.waitForTimeout(300);
    await shot(page2, "nl_strip_absent_1440x900.png", 1440, 900);
    const cdp2 = await page2.context().newCDPSession(page2);
    await page2.setViewportSize({ width: 1258, height: 622 });
    await cdp2.send("Emulation.setDeviceMetricsOverride", { width: 1258, height: 622, deviceScaleFactor: 1, mobile: false });
    await page2.waitForTimeout(400);
    const vp2 = await page2.evaluate(() => ({ iw: window.innerWidth, ih: window.innerHeight, strips: document.querySelectorAll(".nl-strip").length }));
    R.ok("absent_viewport_pinned_1258x622", vp2.iw === 1258 && vp2.ih === 622 && vp2.strips === 0, vp2);
    await page2.evaluate(() => {
      const w = document.getElementById("radarwrap");
      if (w) window.scrollTo(0, w.getBoundingClientRect().top + window.scrollY - 60);
    });
    await page2.waitForTimeout(200);
    await shot(page2, "nl_strip_absent_1258x622.png", 1258, 622);
  }
  R.ok("artifact_hash_stable_during_without_run", sha256(fs.readFileSync(withoutPath)) === hashStart.without, { at_start: short(hashStart.without) });
  await page2.context().close();

  // =========================================================================
  // RUN 3 — reduced motion: 0 animation frames for the arrival pulse
  // =========================================================================
  const errorsBeforeRM = consoleErrors.length;
  const ctx3 = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, reducedMotion: "reduce" });
  const page3 = await ctx3.newPage();
  page3.on("pageerror", (e) => consoleErrors.push("pageerror(rm): " + String(e && e.message).slice(0, 200)));
  page3.on("console", (m) => { if (m.type() === "error") consoleErrors.push("console(rm): " + String(m.text()).slice(0, 200)); });
  await page3.goto(fileUrl(withPath), { waitUntil: "load", timeout: 300000 });
  await openRadar(page3);
  const rm = await page3.evaluate(() => {
    const pulseEls = Array.from(document.querySelectorAll("#nl-strip .nl-new-pulse"));
    const row = document.querySelector('#nl-strip .nl-row[data-newarrival="1"]');
    const mark = row ? row.querySelector(".nl-newmark") : null;
    const fill = document.querySelector("#nl-strip .nl-agebar-fill");
    return {
      pulse_nodes: pulseEls.length,
      pulse_animation: pulseEls.length ? getComputedStyle(pulseEls[0]).animationName : "no-node",
      pulse_iterations: pulseEls.length ? getComputedStyle(pulseEls[0]).animationIterationCount : null,
      new_row: !!row,
      new_mark_text: mark ? mark.textContent.trim() : null,
      new_mark_visible: mark ? mark.getBoundingClientRect().width > 0 : false,
      age_fill_animation: fill ? getComputedStyle(fill).animationName : null,
      rows: document.querySelectorAll("#nl-strip .nl-row").length,
      lanes: document.querySelectorAll("#nl-strip .nl-lane-btn").length,
      lamp_texts: Array.from(document.querySelectorAll("#nl-strip .nl-lamp-text")).map((e) => e.textContent.trim()),
    };
  });
  R.ok("reduced_motion_pulse_has_zero_animation", rm.pulse_animation === "none" && rm.age_fill_animation === "none", { pulse: rm.pulse_animation, age_fill: rm.age_fill_animation, iterations: rm.pulse_iterations });
  R.ok("reduced_motion_keeps_every_feature", rm.rows >= 4 && rm.lanes === 2 && rm.lamp_texts.length >= 4 && rm.pulse_nodes >= 1, rm);
  R.ok("reduced_motion_keeps_the_static_arrival_marker", rm.new_row === true && rm.new_mark_text === "NEW" && rm.new_mark_visible === true, { row: rm.new_row, mark: rm.new_mark_text, visible: rm.new_mark_visible });
  receipt.console_errors.reduced_motion = consoleErrors.length - errorsBeforeRM;
  R.ok("no_console_errors_under_reduced_motion", (consoleErrors.length - errorsBeforeRM) === 0, consoleErrors.slice(errorsBeforeRM));
  await ctx3.close();
  await browser.close();

  // =========================================================================
  // receipt
  // =========================================================================
  const hashEnd = { with: sha256(fs.readFileSync(withPath)), without: sha256(fs.readFileSync(withoutPath)) };
  receipt.hashes.at_end = { with: short(hashEnd.with), without: short(hashEnd.without) };
  R.ok("artifact_hash_stable_end_to_end", hashEnd.with === hashStart.with && hashEnd.without === hashStart.without, { start: receipt.hashes.at_start, end: receipt.hashes.at_end });

  const failed = checks.filter((c) => !c.ok);
  const passed = checks.length - failed.length;
  receipt.passed = passed;
  receipt.failed = failed.length;
  receipt.total_console_errors = consoleErrors.length;
  receipt.checks = checks;
  if (flags.json) fs.writeFileSync(path.resolve(String(flags.json)), JSON.stringify(receipt, null, 1), "utf8");

  console.log("RECEIPT: passed=" + passed + " failed=" + failed.length + " checks=" + checks.length +
    " console_errors=" + consoleErrors.length + " shots=" + receipt.shots.length +
    " with_sha=" + short(hashStart.with) + (hashEnd.with === hashStart.with ? "(stable)" : "(CHANGED)") +
    " without_sha=" + short(hashStart.without) + (hashEnd.without === hashStart.without ? "(stable)" : "(CHANGED)"));
  failed.forEach((f) => console.log("FAIL " + f.name + " :: " + JSON.stringify(f.detail).slice(0, 600)));
  receipt.shots.forEach((s) => console.log("SHOT " + s.file + " bytes=" + s.bytes));
  if (!wantShots) console.log("NOTE screenshots skipped (--no-shots)");
  process.exit(failed.length === 0 ? 0 : 1);
})().catch((err) => {
  console.log("RECEIPT: passed=0 failed=1 checks=0 console_errors=0 shots=0 (probe crashed)");
  console.error("PROBE ERROR: " + (err && err.stack ? err.stack : err));
  process.exit(2);
});
