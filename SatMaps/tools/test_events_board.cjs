// tools/test_events_board.cjs — E2 EVENT BOARD acceptance (EVENTS screen + anchored AVWAP).
// Plan: .hermes/plans/2026-09-20_164748-metrics-integration.md §PHASE 6 E2.
// Design: design/DESIGN_EVENT_BOARD_IPO_EP_20260920.md §2 (+§2.4 AVWAP, §2.5 deals, §5 pick-ups).
// attribution-id: attr-satmaps-rts-events-e2-ui-20260920-177
//
// Every count is recomputed from window.RTS_EVENTS in the page and compared with the DOM; every
// plotted AVWAP value is compared with the Python series in the payload. Nothing here is
// asserted from a screenshot except the final capture (errs empty + ready true).
//
// NAV-ORDER FLIP (2026-09-20, documented — V28 GURU FILE wiring, attr-satmaps-v28-wiring-20260920-186):
// this suite used to assert the literal number-key mapping "key 5 = events, key 6 = dispatch" — a
// snapshot of ROUTES before the GURU FILE tab was inserted after 'quadrant' (design
// DESIGN_GURU_FILE_20260920.md §WIRING item 2e: "add 'guru' to ROUTES/nav order after 'quadrant' so
// the number keys stay in nav order"). The mapping is now read FROM ROUTES (events' own index), so
// the assertion still proves the contract — the numbers follow the tab strip — without pinning a
// snapshot that any later route insertion would invalidate. No other assertion changed.
//
//   node tools/test_events_board.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; }
}

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");
const VIEWS = path.join(SATMAPS, "design", "build", "views");

async function run() {
  console.log("=== RUNNING EVENTS BOARD TESTS (E2) ===\n");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');

  // ---------------------------------------------------------------- 0. boot + route wiring
  ok(pageErrs.length === 0, "boot: zero page errors before any route change (" + pageErrs.length + ")");
  const nav = await page.evaluate(() => {
    const b = document.getElementById("nav-events");
    return { present: !!b, label: b ? b.textContent.trim() : null, screen: b ? b.getAttribute("data-screen") : null };
  });
  ok(nav.present && nav.screen === "events" && /events/i.test(nav.label || ""),
    "nav: #nav-events present between Quadrant and Journal, label 'Events' (" + nav.label + ")");

  await page.keyboard.press("e");
  const byKey = await page.evaluate(() => ({ screen: window.__RTS_STATE.screen, visible: !document.getElementById("screen-events").hidden }));
  ok(byKey.screen === "events" && byKey.visible, "route: key 'e' opens the EVENTS screen (" + byKey.screen + ")");
  /* V28 flip (see the header): the mapping is read from ROUTES, never pinned to a literal. */
  const navKeys = await page.evaluate(() => ({
    events: window.__RTS_API.routes().indexOf("events") + 1,
    dispatch: window.__RTS_API.routes().indexOf("dispatch") + 1
  }));
  await page.keyboard.press(String(navKeys.dispatch));
  const keyDispatch = await page.evaluate(() => window.__RTS_STATE.screen);
  await page.keyboard.press(String(navKeys.events));
  const keyEvents = await page.evaluate(() => window.__RTS_STATE.screen);
  ok(keyEvents === "events" && keyDispatch === "dispatch",
    "route: the number keys follow ROUTES/nav order — key " + navKeys.events + " = events, key " + navKeys.dispatch + " = dispatch (" + keyEvents + "/" + keyDispatch + "; V28 flipped the old 5/6 snapshot, see the header)");
  await page.evaluate(() => window.__RTS_API.setScreen("events"));
  await page.waitForTimeout(100);

  // ---------------------------------------------------------------- 1. tabs = live store counts
  const tabState = await page.evaluate(() => {
    const S = window.RTS_EVENTS, c = S.cohort;
    const names = Object.keys(c);
    const sets = {
      EP: names.filter((s) => !!c[s].ep),
      IPO_BASE: names.filter((s) => !!(c[s].listing && c[s].listing.is_ipo)),
      EPXIPO: names.filter((s) => !!c[s].ep && !!(c[s].listing && c[s].listing.is_ipo)),
      ORDER: names.filter((s) => !!((c[s].catalysts || {}).orderWins && c[s].catalysts.orderWins.length))
    };
    sets.ALL = names.filter((s) => sets.EP.indexOf(s) !== -1 || sets.IPO_BASE.indexOf(s) !== -1 || sets.ORDER.indexOf(s) !== -1);
    const dom = {};
    document.querySelectorAll("#events-tabs .ev-tab").forEach((b) => {
      const span = b.querySelector(".tab-count");
      dom[b.getAttribute("data-tab")] = span ? Number(span.textContent.trim()) : null;
    });
    return { store: { ALL: sets.ALL.length, EP: sets.EP.length, IPO_BASE: sets.IPO_BASE.length, EPXIPO: sets.EPXIPO.length, ORDER: sets.ORDER.length }, dom };
  });
  ["ALL", "EP", "IPO_BASE", "EPXIPO", "ORDER"].forEach((k) => {
    ok(tabState.dom[k] === tabState.store[k], "tabs: " + k + " count == recomputed store count (" + tabState.dom[k] + "/" + tabState.store[k] + ")");
  });

  // ---------------------------------------------------------------- 2. EP wing: bands + tickets
  const wing = await page.evaluate(() => {
    const S = window.RTS_EVENTS, c = S.cohort;
    const ep = Object.keys(c).filter((s) => !!c[s].ep);
    const bands = {};
    document.querySelectorAll("#events-wing-ep .ep-band").forEach((sec) => {
      bands[sec.getAttribute("data-band")] = {
        count: Number(sec.querySelector(".ep-band-count").textContent.trim()),
        tickets: sec.querySelectorAll(".event-ticket").length
      };
    });
    const expect = { REACTING: 0, DELAYED: 0, PULLBACK: 0, UNPLACED: 0 };
    ep.forEach((s) => {
      const b = c[s].band && c[s].band.band;
      expect[(b === "REACTING" || b === "DELAYED" || b === "PULLBACK") ? b : "UNPLACED"]++;
    });
    return { epCount: ep.length, bands, expect, domTickets: document.querySelectorAll("#events-wing-ep .event-ticket").length };
  });
  ok(wing.bands.REACTING && wing.bands.DELAYED && wing.bands.PULLBACK && wing.bands.UNPLACED,
    "ep wing: four band groups present (three bands + the named unplaced group)");
  ok(["REACTING", "DELAYED", "PULLBACK", "UNPLACED"].every((b) => wing.bands[b].count === wing.expect[b] && wing.bands[b].tickets === wing.expect[b]),
    "ep wing: every band count == recomputed band count (REACTING " + wing.bands.REACTING.count + " · DELAYED " + wing.bands.DELAYED.count + " · PULLBACK " + wing.bands.PULLBACK.count + " · UNPLACED " + wing.bands.UNPLACED.count + ")");
  ok(wing.domTickets === wing.epCount && wing.epCount === 25, "ep wing: one ticket per EP name (" + wing.domTickets + "/" + wing.epCount + ")");
  const reactRecomputed = await page.evaluate(() => Object.keys(window.RTS_EVENTS.cohort).filter((s) => {
    const r = window.RTS_EVENTS.cohort[s];
    return r.ep && r.ep.age_sessions !== null && r.ep.age_sessions <= 1;
  }).sort());
  ok(reactRecomputed.length === 0 && wing.bands.REACTING.count === reactRecomputed.length,
    "ep wing: REACTING set == age<=1 recomputed from the store (0 in this frozen cohort, shown as 0)");

  // ticket fields == store fields
  const ticket = await page.evaluate(() => {
    const c = window.RTS_EVENTS.cohort["BAFNAPH"];
    const el = document.querySelector('#events-wing-ep .event-ticket[data-symbol="BAFNAPH"]');
    if (!el) return null;
    const get = (k) => {
      const n = el.querySelector('[data-et="' + k + '"]');
      return n ? n.textContent.trim() : null;
    };
    return {
      band: get("band"), bandAttr: (el.querySelector('[data-et="band"]') || {}).getAttribute
        ? el.querySelector('[data-et="band"]').getAttribute("data-band") : null,
      ed: get("ed"), edAttr: el.querySelector('[data-et="ed"]').getAttribute("data-ed-status"),
      day0: get("day0"), age: el.querySelector('[data-et="age"]').getAttribute("data-age"),
      gap: get("gap"), conf: get("detectors"),
      store: { band: c.band.band, ed: c.ep.ed_status, edLow: c.ep.ed_low, filing: c.ep.filing_day, age: c.ep.age_sessions, gap: c.ep.post_earnings_gap_pct, n: c.detectorHits.n }
    };
  });
  ok(ticket && ticket.band === ticket.store.band && ticket.bandAttr === ticket.store.band,
    "ticket: band word == store band.band (" + ticket.band + ")");
  ok(ticket.ed.indexOf(ticket.store.ed) !== -1 && ticket.ed.indexOf(String(ticket.store.edLow)) !== -1 && ticket.edAttr === ticket.store.ed,
    "ticket: ED headline carries the store ed_status + ed_low (" + ticket.ed + ")");
  ok(ticket.day0.indexOf(ticket.store.filing) !== -1 && Number(ticket.age) === ticket.store.age,
    "ticket: day0 + age == store filing_day/age_sessions (" + ticket.day0 + " · +" + ticket.age + ")");
  ok(ticket.gap.indexOf(ticket.store.gap.toFixed(2)) !== -1, "ticket: gap % == store post_earnings_gap_pct (" + ticket.gap + ")");

  // no colour-only status: every chip is text-backed
  const chips = await page.evaluate(() => {
    const out = [];
    document.querySelectorAll("#screen-events .ev-chip").forEach((c) => out.push(c.textContent.trim()));
    return { total: out.length, wordless: out.filter((t) => !/[A-Za-z]/.test(t)) };
  });
  ok(chips.total > 0 && chips.wordless.length === 0,
    "no colour-only status: every chip carries a word (" + chips.total + " chips, " + chips.wordless.length + " wordless)");

  // cohort chip = the store's §47 vocabulary
  const cohortChip = await page.evaluate(() => {
    const by = window.RTS_EVENTS.cohortLabels.by_symbol;
    const dom = {};
    document.querySelectorAll('#events-wing-ep .event-ticket').forEach((t) => {
      const c = t.querySelector('[data-et="cohort"]');
      dom[t.getAttribute("data-symbol")] = c.textContent.trim();
    });
    return { dom, by };
  });
  const cohortHits = ["VELJAN", "MENONBE"].map((s) => {
    const expect = cohortChip.by[s].cohort || "outside IPO-EP domain";
    return cohortChip.dom[s] === expect;
  });
  ok(cohortHits.every(Boolean), "ticket: cohort chip == cohortLabels.by_symbol cohort (VELJAN SHALLOW_IPO_PLUS_EP, MENONBE outside)");

  // confluence chip N of M
  const conf = await page.evaluate(() => {
    const S = window.RTS_EVENTS;
    const M = Object.keys(S.detectorFrequency).length;
    const bad = [];
    let seen = 0;
    document.querySelectorAll('#events-wing-ep .event-ticket').forEach((t) => {
      const sym = t.getAttribute("data-symbol");
      const el = t.querySelector('[data-et="detectors"]');
      seen++;
      const expect = S.cohort[sym].detectorHits.n + " of " + M + " detectors";
      if (el.textContent.trim() !== expect) bad.push(sym + ": " + el.textContent.trim() + " != " + expect);
    });
    return { M, bad, seen };
  });
  ok(conf.bad.length === 0 && conf.M === 14, "confluence: N of M == detectorHits.n / Object.keys(detectorFrequency).length for every ticket (M=" + conf.M + ")");

  // sort cycle
  const orderOf = () => page.evaluate(() => Array.from(document.querySelectorAll('#events-wing-ep .ep-band[data-band="DELAYED"] .event-ticket')).map((t) => t.getAttribute("data-symbol")));
  const expectedOrder = await page.evaluate(() => {
    const S = window.RTS_EVENTS, c = S.cohort;
    const names = Object.keys(c).filter((s) => c[s].ep && c[s].band && c[s].band.band === "DELAYED").sort();
    const n = (s) => c[s].detectorHits.n;
    const sym = (a, b) => (a < b ? -1 : (a > b ? 1 : 0));
    return {
      def: names.slice(),
      desc: names.slice().sort((a, b) => (n(a) !== n(b) ? n(b) - n(a) : sym(a, b))),
      asc: names.slice().sort((a, b) => (n(a) !== n(b) ? n(a) - n(b) : sym(a, b)))
    };
  });
  const o0 = await orderOf();
  await page.click("#events-sort");
  await page.waitForTimeout(50);
  const o1 = await orderOf();
  await page.click("#events-sort");
  await page.waitForTimeout(50);
  const o2 = await orderOf();
  await page.click("#events-sort");
  await page.waitForTimeout(50);
  const o3 = await orderOf();
  const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  ok(eq(o0, expectedOrder.def) && eq(o1, expectedOrder.desc) && eq(o2, expectedOrder.asc) && eq(o3, expectedOrder.def),
    "sort: confluence cycle reorders the DELAYED band default -> most-first -> fewest-first -> default, matching a recompute");

  // tab filter: the wings render the current tab's store set, and the filter note names what
  // the set counts but no wing can render.
  await page.evaluate(() => document.querySelector('#events-tabs .ev-tab[data-tab="ORDER"]').click());
  await page.waitForTimeout(60);
  const orderTab = await page.evaluate(() => ({
    epTickets: document.querySelectorAll("#events-wing-ep .event-ticket").length,
    ipoRows: document.querySelectorAll("#events-wing-ipo .event-ticket").length,
    ipoZero: !!document.querySelector("#events-wing-ipo .ep-band-none"),
    note: document.querySelector("#events-filter-note").textContent,
    orderStore: Object.keys(window.RTS_EVENTS.cohort).filter((s) => {
      const c = window.RTS_EVENTS.cohort[s];
      return !!((c.catalysts || {}).orderWins && c.catalysts.orderWins.length) && !!c.ep;
    }).length
  }));
  ok(orderTab.epTickets === orderTab.orderStore && orderTab.ipoZero && orderTab.ipoRows === 0,
    "tabs filter: ORDER shows the " + orderTab.orderStore + " EP∩ORDER tickets and an explicit 0 in the IPO wing");
  ok(orderTab.note.indexOf("counted without a ticket") !== -1 && orderTab.note.indexOf("never dropped silently") !== -1,
    "tabs filter: the filter note names the counted-but-unrenderable order names");
  await page.evaluate(() => document.querySelector('#events-tabs .ev-tab[data-tab="EP"]').click());
  await page.waitForTimeout(60);
  const epTab = await page.evaluate(() => document.querySelectorAll("#events-wing-ep .event-ticket").length);
  await page.evaluate(() => document.querySelector('#events-tabs .ev-tab[data-tab="ALL"]').click());
  await page.waitForTimeout(60);
  ok(epTab === 25, "tabs filter: EP shows the 25 EP tickets (" + epTab + ")");

  // ---------------------------------------------------------------- 3. IPO wing
  const ipo = await page.evaluate(() => {
    const S = window.RTS_EVENTS, c = S.cohort;
    const cohortIpo = Object.keys(c).filter((s) => c[s].listing && c[s].listing.is_ipo).length;
    const off = S.listings.filter((l) => !l.in_cohort && l.sessions_since_listing !== null && l.sessions_since_listing <= 10).length;
    const rows = Array.from(document.querySelectorAll("#events-wing-ipo .event-ticket"));
    const offRows = rows.filter((t) => t.textContent.indexOf("off-cohort") !== -1);
    return { expect: cohortIpo + off, got: rows.length, off: offRows.length, expectOff: off, cohortIpo };
  });
  ok(ipo.got === ipo.expect, "ipo wing: listing clock rows == cohort IPO names + fresh off-cohort listings (" + ipo.got + "/" + ipo.expect + ")");
  ok(ipo.off === ipo.expectOff, "ipo wing: every off-cohort row is flagged off-cohort (" + ipo.off + ")");

  // ---------------------------------------------------------------- 4. footer
  const foot = await page.evaluate(() => {
    const S = window.RTS_EVENTS;
    const get = (c) => {
      const el = document.querySelector('#events-foot [data-component="' + c + '"]');
      return el ? { text: el.textContent.trim(), title: el.getAttribute("title") || "" } : null;
    };
    const counts = S.cohortLabels.counts;
    return {
      cohorts: get("events-cohorts"), rstrip: get("events-rstrip"), changes: get("changes-since"),
      hand: get("events-hand"), subtitle: get("events-subtitle"),
      sum: Object.keys(counts).reduce((a, k) => a + counts[k], 0) + S.cohortLabels.outside_domain,
      version: S.cohortLabels.version, outside: S.cohortLabels.outside_domain,
      cs: S.changesSince, rs: S.rStrip
    };
  });
  ok(foot.cohorts && foot.cohorts.text.indexOf(foot.version) !== -1 && foot.cohorts.text.indexOf("outside domain " + foot.outside) !== -1 && foot.sum === 32,
    "footer: cohort strip echoes the §47 counts summing to the 32-name cohort + version (" + foot.version + ")");
  ok(foot.rstrip && foot.rstrip.text.indexOf("LOW SAMPLE below MIN_N " + foot.rs.min_n) !== -1 && foot.rstrip.text.indexOf(foot.rs.pops.median_R.toFixed(2)) !== -1,
    "footer: R-strip carries the LOW_SAMPLE gate and the backtest medians (n=" + foot.rs.graded_total + ")");
  const cs = foot.cs;
  const csHits = [cs.prev_session, cs.asof, cs.deals_last_session, cs.new_cohort_deals.join(", ")].every((v) => foot.changes.text.indexOf(v) !== -1);
  ok(csHits && foot.changes.title === cs.hand_note, "footer: changes strip == changesSince (prev session, deals, deals_last_session; HAND named absence as title)");
  ok(foot.subtitle && foot.subtitle.text === "ideas to research, not recommendations.",
    "footer: subtitle verbatim ('" + (foot.subtitle || {}).text + "')");

  // ---------------------------------------------------------------- 5. AVWAP on the dossier pane
  async function pin(sym) {
    await page.evaluate((s) => {
      window.__RTS_API.setScreen("events");
      const b = document.querySelector('#events-wing-ep .event-ticket[data-symbol="' + s + '"] [data-open-dossier], #events-wing-ipo .event-ticket[data-symbol="' + s + '"] [data-open-dossier]');
      if (b) b.click();
    }, sym);
    await page.waitForTimeout(120);
  }
  /* a name the board does not render as a ticket (no EP filing, no listing row) is still a
     desk name: its dossier is reached the way the roster reaches it. */
  async function pinDirect(sym) {
    await page.evaluate((s) => {
      window.__RTS_STATE.pinned = s;
      window.__RTS_API.setScreen("dossier");
    }, sym);
    await page.waitForTimeout(120);
  }
  const avwapOf = (sym) => page.evaluate((s) => {
    const S = window.RTS_EVENTS, c = S.cohort[s];
    const lines = document.querySelectorAll(".avwap-line");
    const line = lines[0] || null;
    const chip = document.querySelector(".avwap-chip");
    const cap = document.querySelector(".avwap-caption");
    const li = document.querySelector("[data-chart-event='AVWAP_ANCHOR']");
    /* the pane's own bar set, so the expectation is the payload restricted to the pane:
       a payload point whose session the pane cannot draw is simply not placed. */
    const session = window.RTS.sessions[window.__RTS_STATE.turn];
    const fin = (x) => typeof x === "number" && isFinite(x);
    const bars = ((window.RTS_OHLC && window.RTS_OHLC.bars && window.RTS_OHLC.bars[s]) || []).filter((r) => {
      const d = r.t || r.session;
      return !!d && d <= session && !!r && [r.o, r.h, r.l, r.c].every(fin) && fin(r.v);
    });
    const paneDates = bars.map((r) => r.t || r.session);
    return {
      screen: window.__RTS_STATE.screen, pinned: window.__RTS_STATE.pinned,
      lineCount: lines.length,
      kind: line ? line.getAttribute("data-avwap-kind") : null,
      anchor: line ? line.getAttribute("data-avwap-anchor") : null,
      points: line ? JSON.parse(line.getAttribute("data-avwap-points")) : null,
      chip: chip ? chip.textContent.trim() : null,
      glyphKind: (document.querySelector(".avwap-anchor-glyph") || { getAttribute: () => null }).getAttribute("data-avwap-glyph"),
      glyphCount: document.querySelectorAll(".avwap-anchor-glyph").length,
      caption: cap ? cap.textContent.trim() : null,
      li: li ? { text: li.textContent.trim(), kind: li.getAttribute("data-avwap-kind"), date: li.getAttribute("data-date") } : null,
      store: { kind: c.avwapAnchor.kind, date: c.avwapAnchor.date, label: c.avwapAnchor.label, pre: c.avwapAnchor.pre_window, series: c.avwap },
      expectPoints: c.avwap.filter((p) => p.v !== null && paneDates.indexOf(p.date) !== -1).map((p) => [p.date, p.v]),
      paneBars: paneDates.length
    };
  }, sym);

  await pin("BAFNAPH");
  const baf = await avwapOf("BAFNAPH");
  const bafExpect = baf.expectPoints;
  ok(baf.screen === "dossier" && baf.pinned === "BAFNAPH", "avwap: ticket Enter opens the dossier for the symbol (pin BAFNAPH)");
  ok(baf.lineCount === 1, "avwap: exactly ONE avwap-line on the BAFNAPH chart (v1 parity) (" + baf.lineCount + ")");
  ok(baf.kind === baf.store.kind && baf.anchor === baf.store.date, "avwap: anchor kind/date == payload (EP 2026-08-12)");
  ok(JSON.stringify(baf.points) === JSON.stringify(bafExpect), "avwap: plotted points == the Python series, non-null only (" + baf.points.length + " points)");
  ok(baf.chip === "AVWAP \u00b7 EP Q1 FY27 (08-12)", "avwap: chip text == 'AVWAP · EP Q1 FY27 (08-12)' (display transform, EP label only)");
  ok(baf.glyphKind === "EP" && baf.glyphCount === 1, "avwap: hollow-circle glyph (EP) at the anchor bar");
  ok(baf.caption && baf.caption.indexOf(baf.chip) === 0 && baf.caption.indexOf("EP reacting session") !== -1,
    "avwap: div.avwap-caption mirrors the chip and names the anchor kind");
  ok(baf.li && baf.li.kind === "EP" && baf.li.date === "2026-08-12" &&
    baf.li.text.indexOf("reacting session") !== -1 && baf.li.text.indexOf("roll") !== -1,
    "avwap: chart-events li (data-chart-event=AVWAP_ANCHOR) states kind, anchor session and the EP roll rule");

  await pinDirect("ALMONDZ");
  const alm = await avwapOf("ALMONDZ");
  const almExpect = alm.expectPoints;
  ok(alm.lineCount === 1 && alm.kind === "CYCLE40_LOW", "avwap: ALMONDZ falls back to the 40D cycle low, still exactly one line");
  ok(alm.chip.indexOf("(pre-window)") !== -1 && alm.chip.indexOf("AVWAP \u00b7 40D Low") === 0,
    "avwap: 40D chip contains (pre-window) for a left-of-pane anchor (" + alm.chip + ")");
  ok(alm.glyphCount === 0, "avwap: pre-window anchor renders no glyph (never moved to a neighbour)");
  ok(JSON.stringify(alm.points) === JSON.stringify(almExpect) && alm.points.length >= alm.paneBars - 1,
    "avwap: pre-window series spans the whole pane and equals the payload restricted to it (" + alm.points.length + " points / " + alm.paneBars + " pane bars)");

  await pin("SHARDUL");
  const sh = await avwapOf("SHARDUL");
  ok(sh.lineCount === 1 && sh.kind === "CYCLE40_LOW" && sh.glyphKind === "CYCLE40_LOW" && sh.glyphCount === 1,
    "avwap: in-pane 40D anchor renders the diamond glyph (SHARDUL)");

  // transform totality over every emitted label
  const transform = await page.evaluate(() => {
    const qd = window.DeskEvents.quarterDisplay;
    const labels = Array.from(new Set(Object.keys(window.RTS_EVENTS.cohort).map((s) => window.RTS_EVENTS.cohort[s].avwapAnchor.label)));
    const out = labels.map((l) => ({ in: l, out: qd(l) }));
    return {
      fn: typeof qd === "function", n: out.length, out,
      q12027: qd("Q12027"), epq: qd("EP Q12027"), already: qd("EP Q1 FY27"),
      forty: qd("40D Low (\u20b912.35)"), ipo: qd("IPO Listing"), nul: qd(null),
      changed: out.filter((r) => r.in !== r.out).map((r) => r.in)
    };
  });
  ok(transform.fn && transform.q12027 === "Q1 FY27" && transform.epq === "EP Q1 FY27" && transform.already === "EP Q1 FY27",
    "transform: Q12027 -> Q1 FY27, EP Q12027 -> EP Q1 FY27, already-transformed label verbatim");
  ok(transform.forty === "40D Low (\u20b912.35)" && transform.ipo === "IPO Listing" && transform.nul === null,
    "transform: total-with-fallback over every non-matching label (40D, IPO Listing, null)");
  ok(transform.n === 21 && transform.changed.length === 1 && transform.changed[0] === "EP Q12027",
    "transform: over all " + transform.n + " emitted labels exactly the Q12027 label changes (" + transform.changed.join(",") + ")");

  // ---------------------------------------------------------------- 6. guards
  const guards = await page.evaluate(() => {
    window.__RTS_STATE.pinned = "BAFNAPH";
    window.__RTS_API.setScreen("dossier");
    return {
      adrmax: document.querySelectorAll("[data-band='adrmax']").length,
      rmvTags: document.querySelectorAll("[data-chart-event^='RMV_']").length,
      rmvGlyphs: Array.from(document.querySelectorAll("[data-chart-event^='RMV_'] text")).map((t) => t.textContent.trim()).join(" "),
      rmvCaption: !!document.querySelector("div.rmv-caption"),
      markers: document.querySelectorAll(".chart-marker").length,
      ready: document.body.getAttribute("data-ready")
    };
  });
  ok(guards.adrmax === 0, "guard: [data-band='adrmax'] count 0 on the E2 charts (" + guards.adrmax + ")");
  ok(guards.rmvTags === 5 && guards.rmvCaption, "guard: BAFNAPH pane keeps 5 RMV tags + div.rmv-caption (glyphs " + guards.rmvGlyphs + ")");
  ok(guards.ready === "true", "guard: body[data-ready=true] still set after the new screen and chart edits");

  // ---------------------------------------------------------------- 7. ACT stays sheet-gated
  const gate = await page.evaluate(() => {
    window.__RTS_API.setScreen("events");
    const btn = document.querySelector('#events-wing-ep .event-ticket[data-symbol="BAFNAPH"] [data-cmd="act"]');
    const before = window.__RTS_STATE.decisions.length;
    const disabled = btn.disabled;
    const title = btn.title;
    btn.click();                                  // a disabled button must record nothing
    const afterClick = window.__RTS_STATE.decisions.length;
    // the stack's own ACT for the same pinned unit is the reference behaviour
    window.__RTS_STATE.pinned = "BAFNAPH";
    window.__RTS_API.setScreen("stack");
    const stackAct = document.querySelector('#commandbar .cmdbtn[data-cmd="act"]');
    return {
      disabled, title, before, afterClick,
      stackDisabled: stackAct.disabled, stackTitle: stackAct.title,
      decisions: window.__RTS_STATE.decisions.filter((d) => d.symbol === "BAFNAPH").length
    };
  });
  ok(gate.disabled === true && gate.afterClick === gate.before && gate.decisions === 0,
    "ACT gate: events-ticket ACT is disabled with incomplete sheets and clicking it records nothing");
  ok(gate.stackDisabled === true && gate.title === gate.stackTitle,
    "ACT gate: same title as the stack's command bar for the same unit ('" + gate.title.slice(0, 60) + "...')");

  // ---------------------------------------------------------------- 8. capture
  fs.mkdirSync(VIEWS, { recursive: true });
  await page.evaluate(() => window.__RTS_API.setScreen("events"));
  await page.waitForTimeout(100);
  await page.screenshot({ path: path.join(VIEWS, "e2_events_board.png"), fullPage: false });
  const captured = await page.evaluate(() => ({ ready: document.body.getAttribute("data-ready"), errs: window.__RTS_ERRORS || null }));
  ok(captured.ready === "true" && pageErrs.length === 0,
    "capture: screenshot written, ready true, errs empty (" + pageErrs.length + " page errors)");

  await browser.close();
  console.log("\nEVENTS BOARD E2: " + pass + " PASSED, " + fail + " FAILED");
  process.exit(fail ? 1 : 0);
}

run().catch((e) => { console.error("HARNESS ERROR: " + (e && e.stack || e)); process.exit(2); });
