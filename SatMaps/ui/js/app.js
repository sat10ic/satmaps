// Gate config is declared first: render() runs at top level during boot and TODAY
// calls evaluateStockGates (via planFor), which reads GATES_CONFIG. Declared later,
// it threw a TDZ ReferenceError and TODAY painted with no plan rows (2026-09-27).
const DEFAULT_GATES_CONFIG = {
  enabled: true,
  adrFloor: { active: true, smallCapMin: 2.5, largeCapMin: 1.2, largeCapTurnoverCr: 20.0 },
  turnoverFloor: { active: true, minCr: 3.0 },
  closeRangeGate: { active: true, minPct: 55 },
  volumeConditioning: { active: true, breakoutRvolMin: 1.30, reversionRvolMax: 0.85 },
  statutoryCollar: { active: true, excludeT2T: true, excludeCircuitLocked: true }
};

function loadGatesConfig() {
  try {
    const raw = localStorage.getItem("satmaps_gates_config");
    if (raw) {
      const parsed = JSON.parse(raw);
      return Object.assign({}, DEFAULT_GATES_CONFIG, parsed);
    }
  } catch (e) {
    console.warn("Failed to load gates config from localStorage", e);
  }
  return JSON.parse(JSON.stringify(DEFAULT_GATES_CONFIG));
}

function saveGatesConfig(cfg) {
  try {
    localStorage.setItem("satmaps_gates_config", JSON.stringify(cfg));
  } catch (e) {
    console.warn("Failed to save gates config to localStorage", e);
  }
}

let GATES_CONFIG = loadGatesConfig();

const DATA = window.DATA = __PAYLOAD_JSON__;
if (!DATA || DATA.schemaVersion !== 2) {
  document.body.innerHTML = `<div style="padding:40px; color:#ef4444; font-family:sans-serif; background:#080c10; height:100vh;">
    <h1 style="font-size:24px; margin-bottom:12px;">${icon("warning", 20)} SCHEMA VERSION ERROR</h1>
    <p style="font-size:14px; color:#e2e8f0;">Unsupported schema version: <b>${DATA ? DATA.schemaVersion : "undefined"}</b> (Expected: <b>2</b>).</p>
    <p style="font-size:12px; color:#94a3b8;">Please rebuild the artifact with <code>python build_theme_matrix.py</code>.</p>
  </div>`;
  throw new Error(`Unsupported schemaVersion: ${DATA ? DATA.schemaVersion : "undefined"}`);
}

function decodeColumnar(col) {
  if (!col || !col.cols || !col.data) return [];
  const cols = col.cols;
  return col.data.map((row) => {
    const obj = {};
    for (let i = 0; i < cols.length; i++) {
      obj[cols[i]] = row[i];
    }
    return obj;
  });
}
if (DATA.rows && !Array.isArray(DATA.rows) && DATA.rows.cols) {
  DATA.rows = decodeColumnar(DATA.rows);
}
if (DATA.etfRows && !Array.isArray(DATA.etfRows) && DATA.etfRows.cols) {
  DATA.etfRows = decodeColumnar(DATA.etfRows);
}

let CANDLE_STORE = null;

async function initCandleStore() {
  if (!DATA || !DATA.candleBuffer || !DATA.candleIndex) return;
  try {
    const binStr = atob(DATA.candleBuffer);
    const bytes = new Uint8Array(binStr.length);
    for (let i = 0; i < binStr.length; i++) {
      bytes[i] = binStr.charCodeAt(i);
    }
    const ds = new DecompressionStream("gzip");
    const writer = ds.writable.getWriter();
    writer.write(bytes);
    writer.close();
    const resp = new Response(ds.readable);
    const ab = await resp.arrayBuffer();
    const i32 = new Int32Array(ab);
    const idxMap = DATA.candleIndex;
    const sessionDates = DATA.sessionDates || [];

    CANDLE_STORE = {
      get(sym) {
        if (!sym) return [];
        const info = idxMap[sym];
        if (!info) return [];
        const [startBar, count] = info;
        const candles = [];
        const dateOffset = Math.max(0, sessionDates.length - count);
        for (let i = 0; i < count; i++) {
          const base = (startBar + i) * 5;
          const o = i32[base] / 100.0;
          const h = i32[base + 1] / 100.0;
          const l = i32[base + 2] / 100.0;
          const c = i32[base + 3] / 100.0;
          const v = i32[base + 4];
          const dStr = sessionDates[dateOffset + i] || "";
          candles.push([o, h, l, c, v, dStr]);
        }
        return candles;
      }
    };
    window.CANDLE_STORE = CANDLE_STORE;
  } catch (err) {
    console.error("Failed to decompress candleBuffer:", err);
  }
  // R2b: the cards' mini-candles can only be built once the store exists. Fill in
  // whatever is on screen right now — one guarded pass, no observers, no loops.
  try { fillVisibleMiniCandles(); } catch (_) {}
  // TODAY paints before this store decodes, so its sparklines (and the candle-based
  // close-range gate inside planFor) had no data on first paint. Repaint once.
  try {
    const t = document.getElementById("today");
    if (t && typeof window.renderToday === "function" && todayScreenActive()) {
      window.renderToday(t);
      if (window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.mountMenu === "function") window.SATMAPS_EXPLORE.mountMenu();
    }
  } catch (_) {}
  // P1-09: the radar's rows are built before this store decodes too, so their
  // sparklines (and any open expanded card's mini chart) are filled here — the
  // same ONE guarded pass, no observers and no loops.
  try { fillVisibleRowSparks(); } catch (_) {}
  // §6.2 chip persistence strip: chips painted before CANDLE_STORE decoded
  // show a hatched skeleton; fill the 5 cells from real closes once here.
  try { fillVisibleChipDays(); } catch (_) {}
  // Part K (owner item 4, 2026-09-23): the Focus Zone's own RANKING reads the
  // candle window (fzStatus measures the last bars), so a zone rendered before
  // the store decoded is stale — it re-renders here, once, on whichever screen
  // is showing. That is why the Beginner step could list different names from
  // the Setups screen for the same session.
  try {
    const zoneHost = document.getElementById("fz-zone") || document.getElementById("fz-zone-s1");
    if (zoneHost) {
      if (STATE.view === "radar") renderRadar();
      else if (shouldRefreshLegacyBeginnerZone()) renderS1();
    }
  } catch (_) { /* the re-render is never fatal */ }
  // A.1fix (2026-09-22): the pass above mounts the mini-candle canvas into cards
  // that were rendered BEFORE the store decoded — and those cards' own
  // render-time applyExplain had already run, so their canvas carried no copy.
  // Stamp the page once more, here, so the late-mounted blocks are covered too.
  try { applyExplain(document.body); } catch (_) {}
}

// Initialize candle store immediately
initCandleStore();

function getStockCandles(r) {
  if (r && r.candles && r.candles.length) return r.candles;
  if (window.CANDLE_STORE && r && r.s) {
    return window.CANDLE_STORE.get(r.s);
  }
  return [];
}

// V1 Phase 8 (Appendix B): every icon on this page is inline SVG from
// ui/icons.manifest.json, inlined by the build into window.SATMAPS_ICONS and read
// through ui/js/icons.js. The svg paints in currentColor, so it takes the colour of
// the text beside it; a name that is not in the manifest renders NOTHING (never a
// substitute glyph, never a broken box).
function icon(name, size) {
  try { return (window.SatMapsIcons && window.SatMapsIcons.svg(name, size)) || ""; } catch (_) { return ""; }
}

let DRAWER_TV_CHART = null;
let WORKSPACE_TV_CHART = null;


function allActiveRows() {
  return (STATE.showEtf && DATA.etfRows && DATA.etfRows.length) ? DATA.rows.concat(DATA.etfRows) : DATA.rows;
}

/* ══ DISCOVERY MODEL — "Moves worth inspection" ══════════════════════════════════
   Consolidated spec §4 step D1 / D1a / D1c
   (design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md), implementing the owner's
   discovery brief. Contract, in the spec's own words: an observed move may appear
   BEFORE edge validation; a plan is a separate contract; absence of a plan is not
   evidence the move did not happen.

   Hard rules this function obeys:
     · sourced from allActiveRows() + DATA.themes — NEVER from r.setups.length, the
       Ready tab, fzMembers(), paBucketOf() or evaluateStockGates();
     · a zero-setup row can qualify;
     · planFor() is NOT called here. It is applied by the view AFTER ranking, purely to
       label plan state, and can never remove an observation;
     · nothing here changes a stop, size, gate or `Plans tonight`.
   Every field read is one the payload already carries, so no new calculation is
   introduced and no number is re-derived. */
function discoveryModel() {
  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
  const themes = (typeof DATA !== "undefined" && DATA && Array.isArray(DATA.themes)) ? DATA.themes : [];
  const rows = allActiveRows();
  const session = (typeof DATA !== "undefined" && DATA && DATA.session) ? String(DATA.session) : null;

  /* ── Lane A · group burst ────────────────────────────────────────────────────
     Spec D1: "Lane A: themes with burstState='BURST'; use burst share
     burstN/burstNMembers, thrustN, name as the candidate pre-sort, not the final
     quality ranking; show total and eligible/liquid denominators, as-of date,
     `observed · not validated`, and member drill." */
  const laneA = [];
  for (const t of themes) {
    if (!t || t.burstState !== "BURST") continue;
    const bn = num(t.burstN), of = num(t.burstNMembers);
    const share = (bn !== null && of) ? bn / of : null;
    /* D1c move-quality dimensions for this lane. Missing data is UNKNOWN and is not
       counted as passing, so `have` is the count of dimensions actually evidenced. */
    const dims = [
      { k: "burst", ok: (bn !== null && !!of), why: `${bn}/${of} members ≥3× volume` },
      { k: "median-return", ok: (num(t.medianC) !== null && t.medianC > 0), why: `member median ${t.medianC}%` },
      { k: "thrust+coverage", ok: (num(t.thrustN) !== null && t.thrustN > 0 && num(t.burstNEligible) !== null), why: `${t.thrustN} thrust · ${t.burstNEligible}/${of} liquid` },
    ];
    laneA.push({
      kind: "theme", lane: "A", name: t.name, grain: t.grain, theme: t,
      share, burstN: bn, burstNMembers: of, thrustN: num(t.thrustN),
      burstNEligible: num(t.burstNEligible), groupRs: num(t.groupRs),
      medianC: num(t.medianC), flowUpFrac: num(t.flowUpFrac),
      burstValidated: t.burstValidated === true,
      dims, have: dims.filter((d) => d.ok).length,
      preSort: [-(share === null ? -1 : share), -(num(t.thrustN) || 0), String(t.name)],
    });
  }
  laneA.sort((x, y) => (y.have - x.have)
    || (x.preSort[0] - y.preSort[0]) || (x.preSort[1] - y.preSort[1])
    || String(x.name).localeCompare(String(y.name)));

  /* ── Lane B · persistent leaders ─────────────────────────────────────────────
     Spec D1: "rows with valid c63 and advancing wStageTxt; use c63,
     wStageSinceSess, RS percentile as the candidate pre-sort … A zero-setup row may
     qualify." D1a: answer how far / how persistent / how timely as SEPARATE reads
     and never collapse them into one opaque score.

     D1c ENTRY FILTER — "Top-strip priority needs evidence from at least two distinct
     dimensions". Measured without any filter: `c63` + advancing-Stage-2 qualified 954 of
     2,576 rows (37% of the universe), and because the pre-sort keyed on absolute c63 the
     five visible slots went to the most extreme names in the market rather than to
     investable leaders. Measured pool sizes at each strictness on this session:

         advancing Stage-2 with valid c63 ....... 954
           ... with >=2 dimensions .............. 714
           ... with 3/3 dimensions .............. 418
           ... AND rs63Pctile >= 90 ............ 181   <- used here

     A "persistent leader" list of 954 names is not a list; 181 is. So entry requires all
     THREE dimensions plus RS63 percentile >= 90. Both the 3/3 rule and the 90 cutoff are
     PROVISIONAL display thresholds, not calibrated constants — the spec says exact
     cutoffs must be logged as candidate values and chosen on discovery data, then
     validated out of sample. Rows that clear the lane predicate but not the filter are
     NOT discarded: they return in `laneB_near` and the D2 receipt reports the dimension
     count, so the cutoff can be tuned with evidence rather than by feel. */
  const RS_FLOOR = 90;   // provisional; log-and-validate per spec D1c
  const laneB = [];
  const laneB_near = [];
  for (const r of rows) {
    if (!r || r.etf) continue;
    const c63 = num(r.c63);
    if (c63 === null) continue;                                   // "valid c63" required
    if (!r.wStageTxt || !/advancing/i.test(String(r.wStageTxt))) continue;
    const since = num(r.wStageSinceSess);
    const rsP = num(r.rs63Pctile);
    const c21 = num(r.c21), c126 = num(r.c126), c7 = num(r.c7);
    const px = num(r.px), distHi = num(r.distHi);
    const dims = [
      { k: "far", ok: (c21 !== null && c21 > 0 && c63 > 0), why: `c21 ${c21}% · c63 ${c63}%` },
      { k: "relative", ok: (rsP !== null && rsP >= RS_FLOOR), why: `3-month rank ${rsP}` },
      { k: "persistent", ok: (since !== null && since > 0), why: `${r.wStageTxt} · ${since} sessions` },
    ];
    const have = dims.filter((d) => d.ok).length;
    const entry = {
      kind: "stock", lane: "B", sym: r.s, row: r,
      c7, c21, c63, c126, rs63Pctile: rsP, rs20Pctile: num(r.rs20Pctile),
      wStageTxt: r.wStageTxt, wStageSinceSess: since,
      /* Carried so the strip can print the row's OWN stage / plan vocabulary
         (`forming (BASE_ON_BASE)`) instead of a generic "TREND" label. Both are
         fields the payload already ships; neither is recalculated here. */
      stage: r.stage || null, planFamily: r.planFamily || null,
      maAlign: r.maAlign || null, ma150SlopePct: num(r.ma150SlopePct),
      distHi, px, rvol20: num(r.rvol20), adtvCr: num(r.adtvCr),
      setups: Array.isArray(r.setups) ? r.setups.slice() : [],
      hazards: Array.isArray(r.hazards) ? r.hazards.slice() : [],
      series: r.series || null, isT2T: r.isT2T === true, circuit: r.circuit || null,
      dims, have,
      /* CANDIDATE PRE-SORT — deliberately NOT the final quality ranking (spec D1).
         Two measured problems, both fixed here:
           1. raw `c63` has no upper bound, so sorting on it sent the visible slots to the
              most extreme names in the market;
           2. pure `rs63Pctile` is outlier-resistant but carries NO liquidity dimension, so
              the top of the list filled with micro-caps (VIJIFIN under ₹5 Cr ADTV,
              KABRAEXTRU whose own plan the Focus Zone refused) — an inspection list nobody
              can act on.
         So liquidity ORDERS the list without gating it: a name clearing ₹5 Cr ADTV sorts
         ahead of a thinner one at the same RS, and thin names remain in the list and in the
         D2 receipt, labelled. ₹5 Cr is the SAME provisional floor the Focus Zone already
         uses — reused so the two surfaces cannot disagree about what "liquid" means. Per
         spec §11.3 C/E no ₹5 Cr line is treated as an alpha boundary; it is an ordering and
         labelling input only. */
      liquid: (num(r.adtvCr) !== null && r.adtvCr >= 5),
      /* `rankedOn` makes the ordering AUDITABLE instead of implied: spec D1c requires the
         reader be able to see WHY a row sits where it does ("Print `why ranked here`").
         Measured motive (2026-09-28): inside the liquid tier the whole ordering reduces to
         `rs63Pctile`, which for these names spans only ~95.4–100.0 — a 4.6-point band. A
         reader seeing SHANTIGOLD demoted cannot otherwise tell that the deciding input was
         a 4-point percentile difference rather than anything about the move itself. */
      rankedOn: [
        { k: "liquidity", v: (num(r.adtvCr) !== null && r.adtvCr >= 5) ? "liquid" : "thin" },
        { k: "rs63Pctile", v: rsP },
        { k: "c63", v: c63 },
        { k: "stageSessions", v: since },
      ],
      preSort: [-(num(r.adtvCr) !== null && r.adtvCr >= 5 ? 1 : 0),
                -(rsP === null ? -1 : rsP), -(c63), -(since === null ? -1 : since)],
    };
    if (have >= 3 && rsP !== null && rsP >= RS_FLOOR) {
      laneB.push(entry);
    } else {
      /* Spec D1c: "retain inspectable rows in the full list" — a row that cleared the
         lane predicate but not the provisional top-strip filter is NOT dropped: it is
         flagged and appended to the full list (S-03, 2026-09-29). The filter itself
         (3/3 + RS >= 90) is provisional and logged as a candidate value. */
      entry.near = true;
      entry.nearReason = (have < 3) ? `${have} of 3 checks` : `3-month rank ${rsP} below ${RS_FLOOR}`;
      laneB_near.push(entry);
    }
  }
  laneB.sort((x, y) => (y.have - x.have)
    || (x.preSort[0] - y.preSort[0]) || (x.preSort[1] - y.preSort[1])
    || (x.preSort[2] - y.preSort[2]) || String(x.sym).localeCompare(String(y.sym)));

  /* ── Lane C · fresh listings ─────────────────────────────────────────────────
     Added 2026-09-28 after the owner read a diamond-cutting row off another tool and
     asked whether a two-name industry move was worth noting. Measured cause of the gap:
     a listing 13 sessions old carries `hist = 13`, so it has NO c21 / c63 / rvol20 /
     adtvCr, and lane B requires a valid c63 — a fresh name can therefore NEVER qualify,
     however violently it moves. The worked example is DEEPA (listed 2026-09-08, +9.75%
     on the session, +24.03% over 7 sessions, `ipo = true`, `IPO_SETUP`) which lane B
     excludes by arithmetic and lane A never sees because its sub-industry's median is
     unmoved.

     Spec D1c is explicit: a fresh-IPO facet "must NOT require unavailable 63-day
     history". So lane C reads DATA.ipoRadar.fresh — the curated fresh-listing lane the
     builder already publishes with its own blockingReason — and scores age-matched
     evidence instead. It is a display lane: no gate, no ranking weight, and a name's
     blockingReason is shown as an execution/formation note, never as a reason to hide it. */
  const laneC = [];
  const ipoRadar = (typeof DATA !== "undefined" && DATA && DATA.ipoRadar) ? DATA.ipoRadar : null;
  const fresh = (ipoRadar && Array.isArray(ipoRadar.fresh)) ? ipoRadar.fresh : [];
  for (const f of fresh) {
    if (!f || !f.symbol) continue;
    const sinceFirst = num(f.sinceFirstClosePct);
    const t3 = num(f.turnover3dCr);
    const age = num(f.ageSessions);
    const pattern = (f.pattern && typeof f.pattern === "object") ? f.pattern : null;
    const pState = pattern ? String(pattern.state || "") : "";
    /* Age-matched move-quality dimensions — deliberately NOT the lane-B tests, because
       the inputs lane B needs do not exist yet for these rows. */
    const dims = [
      { k: "age-matched-return", ok: (sinceFirst !== null && sinceFirst > 0), why: `since first close ${sinceFirst}%` },
      { k: "participation", ok: (t3 !== null && t3 > 0), why: t3 === null ? "turnover unknown" : `3-session turnover ₹${t3}Cr` },
      { k: "holding/contracting", ok: !!pState && !/no contraction/i.test(pState), why: pState || "pattern state unknown" },
    ];
    laneC.push({
      kind: "ipo", lane: "C", sym: f.symbol, ipo: f, listed: f.listed || null,
      ageSessions: age, sinceFirstClosePct: sinceFirst, turnover3dCr: t3,
      stage: f.stage || null, planFamily: f.planFamily || null,
      blockingReason: f.blockingReason || null,
      patternState: pState || null, patternNote: (pattern && pattern.failedClause) || null,
      dims, have: dims.filter((d) => d.ok).length,
      preSort: [-(sinceFirst === null ? -1 : sinceFirst), -(t3 === null ? -1 : t3)],
    });
  }
  laneC.sort((x, y) => (y.have - x.have)
    || (x.preSort[0] - y.preSort[0]) || (x.preSort[1] - y.preSort[1])
    || String(x.sym).localeCompare(String(y.sym)));

  /* Deduplicate: a stock named in both lanes is ONE row carrying BOTH reason badges
     (spec D1: "Deduplicate names but preserve both reason badges"). Lane A is a theme,
     so a theme and a stock never collide by key. */
  const seen = new Map();
  const merged = [];
  for (const x of laneB.concat(laneC).concat(laneA)) {
    const key = (x.kind === "theme") ? ("T:" + x.name) : ("S:" + x.sym);
    if (seen.has(key)) { seen.get(key).also = (seen.get(key).also || []).concat([x.lane]); continue; }
    seen.set(key, x);
    merged.push(x);
  }

  /* D1c display budget: at most FIVE initial rows, no more than TWO from one theme or
     reviewed family. Cap only the initial viewport — `all` stays complete so the full
     list is one click away and nothing is silently truncated.

     LANE RESERVATION (added 2026-09-28 from a measured failure): with one merged pre-sort
     the lanes COMPETE, and lane B's ~180 members outranked lane A's 2 themes — so the five
     visible rows were all persistent leaders and Sugar's BURST, which the spec's own
     pass/fail names explicitly, was absent from the visible strip. D1c requires that a
     qualifying group-burst route AND a persistent-leader route both be preserved "when each
     exists". A guarantee that depends on where a sort happens to land is not a guarantee,
     so one slot is RESERVED per lane that has a qualifying candidate, and the remaining
     slots are filled from the merged ranked list. Reserved slots do not by-pass PER_THEME;
     if a lane's best candidate would breach the per-theme cap it is skipped and the slot
     falls through to the merged list. Reserved names leave `rest`, so nothing is
     double-listed. */
  const isNum2 = (v) => typeof v === "number" && isFinite(v);
  const TOP = 5, PER_THEME = 2;
  const themeKeyOf = (x) => {
    if (x.kind === "theme") return x.name;
    if (x.kind === "ipo") return "IPO:" + (x.sym || "?");
    return (x.row && x.row.sub) ? x.row.sub : "(none)";
  };
  const perTheme = new Map();
  const top = [], rest = [];
  const take = (x) => {
    const k = themeKeyOf(x);
    const n = perTheme.get(k) || 0;
    if (n >= PER_THEME) return false;
    top.push(x); perTheme.set(k, n + 1);
    return true;
  };
  // Pass 1 — reserve one slot per lane that has a qualifying candidate, in lane order.
  const reserved = new Set();
  for (const laneList of [laneA, laneB, laneC]) {
    if (top.length >= TOP) break;
    const cand = (laneList || []).find((x) => !reserved.has(x));
    if (!cand) continue;
    if (take(cand)) reserved.add(cand);
  }
  // Pass 2 — fill the remaining slots from the merged ranked list.
  for (const x of merged) {
    if (top.length >= TOP) break;
    if (reserved.has(x)) continue;
    take(x);
  }
  // Pass 3 — anything not shown goes to `rest`, preserving the merged order.
  const shown = new Set(top);
  for (const x of merged) if (!shown.has(x)) rest.push(x);

  /* `all` (the full list behind the one-click expand) carries the merged ranked rows
     PLUS the near-filter rows (S-03, 2026-09-29): spec D1c — "retain inspectable rows
     in the full list" and "do not silently truncate the underlying result". Near rows
     carry `near` + `nearReason` and render a below-filter badge. A near row is dropped
     only if the merged list already carries the same key (never render twice). */
  const nearAll = laneB_near.filter((x) => !seen.has((x.kind === "theme") ? ("T:" + x.name) : ("S:" + x.sym)));
  return { session, all: merged.concat(nearAll), top, rest, laneA, laneB, laneB_near, laneC, reserved, RS_FLOOR, TOP, PER_THEME, isNum: isNum2 };
}
if (typeof window !== "undefined") window.discoveryModel = discoveryModel;

// isNum: the ONE numeric guard the card tiles use. A null / undefined / NaN is
// never rendered as a zero (R3) - it renders as nothing at all.
function isNum(v) { return typeof v === "number" && isFinite(v); }

/** Paint the two hero-map directions onto a card tile.
 *  MUST be called AFTER every el.innerHTML assignment for that tile: innerHTML
 *  replaces all children, so anything appended before it is destroyed. This
 *  function is therefore called at the very tail of buildChip.
 *
 *  Direction 1 (strata, hero spec §3.1): the week and month strips under today's
 *  main band, each coloured on its OWN scale (5D ±6% endpoints, 1M ±12%), so
 *  "up today, down over the month" is visible rather than inferred.
 *  Direction 2 (tiers, §2.2): the RS ring, the money line and the entry-style
 *  note, only for the tiers that earn them.
 *  R3: a null RS / ADR / pivot / turnover produces NO element, never a zero. */
function paintChipStrataAndTiers(el, r, tier, splits) {
  if (!el || !r) return;
  if (splits) {
    el.classList.add("has-strata");
    const w5 = pickReturn(r, "c5"), m1 = pickReturn(r, "c21");
    const mo = document.createElement("span");           // month first => ends up at the BOTTOM
    mo.className = "chip-strip chip-strip-month";
    if (isNum(m1)) mo.style.background = colourReturn(m1);
    mo.setAttribute("data-band", "month");
    mo.setAttribute("aria-hidden", "true");
    const wk = document.createElement("span");           // then week => above the month
    wk.className = "chip-strip chip-strip-week";
    if (isNum(w5)) wk.style.background = colourReturn(w5);
    wk.setAttribute("data-band", "week");
    wk.setAttribute("aria-hidden", "true");
    el.appendChild(mo);
    el.appendChild(wk);
  }
  if (tier === "A") return;
  el.classList.add("has-tier-content");
  // Tier B: the 20-bar close sparkline, the LAST remaining hero-spec §2.2 item.
  // SVG rather than canvas (945 canvases is unaffordable; an SVG is DPR-correct for
  // free and assertable in the DOM). `r.seq` is the payload's own close history —
  // the same source the tile's existing inset box reads, so there is ONE number per
  // displayed value (R5). Fewer than 2 closes draws nothing; none are invented (R3).
  if (tier !== "A") {
    const seq = Array.isArray(r.seq) ? r.seq.slice(-20) : null;
    if (seq && seq.length >= 2) {
      const W = 60, H = 12;
      const sp = sparkPath(seq, W, H);
      if (sp.d) {
        const NS = "http://www.w3.org/2000/svg";
        const svg = document.createElementNS(NS, "svg");
        svg.setAttribute("class", "chip-spark");
        svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
        svg.setAttribute("preserveAspectRatio", "none");
        svg.setAttribute("aria-hidden", "true");
        const area = document.createElementNS(NS, "polygon");
        area.setAttribute("class", "chip-spark-fill");
        area.setAttribute("points", `0,${H} ` + sp.d.replace(/ /g, " ") + ` ${W},${H}`);
        const line = document.createElementNS(NS, "polyline");
        line.setAttribute("class", "chip-spark-line");
        line.setAttribute("points", sp.d);
        svg.appendChild(area);
        svg.appendChild(line);
        el.appendChild(svg);
        // The sparkline now lives IN the week strip, so the strip must not also
        // paint its own colour under it (CSS: .chip.has-spark .chip-strip-week).
        el.classList.add("has-spark");
        el.setAttribute("data-spark-points", String(sp.points.length));
      }
    }
  }
  if (tier === "C" || tier === "D") {
    const rs = r.rs63Pctile;
    if (isNum(rs)) {
      const ring = document.createElement("span");
      ring.className = "chip-rs-ring";
      ring.style.setProperty("--rs-frac", String(Math.max(0, Math.min(100, rs)) / 100));
      ring.setAttribute("data-rs", String(Math.round(rs)));
      ring.setAttribute("aria-label", `RS ${Math.round(rs)} of 100`);
      el.appendChild(ring);
    }
  }
  if (tier !== "D") return;
  // ONE line only. Measured 2026-09-26 (screenshot): two 10px lines under a 13px
  // ticker inside a 30px tile OVERLAPPED the ticker's own text - the money line and
  // the style note fought for the same 8px of space. The style line is dropped here
  // for exactly that reason: it is already the card's and the drawer's ENTRY line,
  // in better words, so repeating it at 10px on a 70px tile earned nothing. It lives
  // in the tile's tooltip instead (data-style-note), where there is room.
  const bits = [];
  if (isNum(r.adtvCr)) bits.push(`₹${r.adtvCr.toFixed(1)} Cr/d`);
  if (isNum(r.adr20)) bits.push(`ADR ${r.adr20.toFixed(1)}%`);
  if (bits.length) {
    const m = document.createElement("span");
    m.className = "chip-money";
    m.textContent = bits.join(" · ");
    el.appendChild(m);
  }
  if (r.styleNote) el.setAttribute("data-style-note", r.styleNote);
}

// pickReturn(row, key): read a window's return off a row, whatever shape it
// arrives in. The payload stores c / c3 / c5 / c7 / c14 / c21 / c63 / c126 as
// scalars, but the strata strips must stay correct if a row is ever handed a
// valueByWindow style map instead, so both are accepted. Returns null (NOT 0)
// when the window has no value - the caller then emits no colour.
function pickReturn(r, key) {
  if (!r) return null;
  var v = r[key];
  if (isNum(v)) return v;
  if (v && typeof v === "object") { var w = v[key]; if (isNum(w)) return w; }
  return null;
}

function colourReturn(c) {
  if (c === null || !isFinite(c)) return "#27272a";
  if (c <= -8) return "#7f1d1d";
  if (c <= -5) return "#991b1b";
  if (c <= -3) return "#dc2626";
  if (c <= -2) return "#ef4444";
  if (c <= -1) return "#f87171";
  if (c <= -0.25) return "#fca5a5";
  if (c <  0.25) return "#3f3f46";
  if (c <  1) return "#86efac";
  if (c <  2) return "#4ade80";
  if (c <  3) return "#22c55e";
  if (c <  5) return "#16a34a";
  if (c <  8) return "#15803d";
  return "#14532d";
}

function colourRS(rs) {
  if (rs === null || !isFinite(rs)) return "#27272a";
  if (rs <= -15) return "#7c2d12";
  if (rs <= -8)  return "#9a3412";
  if (rs <= -4)  return "#c2410c";
  if (rs <= -1.5) return "#ea580c";
  if (rs <= -0.5) return "#f97316";
  if (rs <   0.5) return "#3f3f46";
  if (rs <   1.5) return "#38bdf8";
  if (rs <   4)   return "#0284c7";
  if (rs <   8)   return "#0369a1";
  return "#075985";
}

function colourReactor(score) {
  if (score === null || !isFinite(score)) return "#27272a";
  if (score >= 3.5) return "#b45309";
  if (score >= 2.5) return "#d97706";
  if (score >= 1.8) return "#f59e0b";
  if (score >= 1.2) return "#475569";
  return "#1e293b";
}

function colourRange(util) {
  if (util === null || !isFinite(util)) return "#27272a";
  if (util >= 2.0) return "#7e22ce";
  if (util >= 1.5) return "#9333ea";
  if (util >= 1.1) return "#a855f7";
  if (util >= 0.7) return "#334155";
  return "#1e293b";
}

function colourVolumeAction(r) {
  if (!r.rvol20 || r.rvol20 < 1.4) return "#1e293b";
  if (r.c >= 1.5) return "#10b981"; // Breakout / Accumulation
  if (r.c <= -1.5) return "#ef4444"; // Breakdown / Distribution
  return "#f59e0b"; // Churn / Absorption
}

// G26: auto chip width — the longest ticker in the universe sets the chip width
// (density floors applied via CSS var), so long NSE tickers never clip.
function updateChipWidth() {
  let maxText = 0;
  try {
    const probe = updateChipWidth._cv || (updateChipWidth._cv = document.createElement("canvas"));
    const ctx = probe.getContext("2d");
    ctx.font = "700 11px -apple-system, sans-serif";
    for (const r of allActiveRows()) {
      if (r.s) maxText = Math.max(maxText, ctx.measureText(r.s).width);
    }
  } catch (e) { return; }
  if (!maxText) return;
  const density = (function(){ try { return localStorage.getItem("satmaps_density") || "md"; } catch(e) { return "md"; } })();
  const base = (density === "sm") ? 58 : (density === "lg") ? 82 : 70;
  const needed = Math.ceil(maxText) + 24; // padding + star/badge margin
  document.documentElement.style.setProperty("--chip-w", Math.max(base, needed) + "px");
}

function getChipColour(r, periodVal) {
  if (STATE.colorMode === "rs") return colourRS(r.rs20);
  if (STATE.colorMode === "reactor") return colourReactor(r.reactor);
  if (STATE.colorMode === "range") return colourRange(r.rangeUtil);
  if (STATE.colorMode === "vola") return colourVolumeAction(r);
  return colourReturn(STATE.inset && (STATE.period === 3 || STATE.period === 5) ? r.c : periodVal);
}

// W15-E1: WCAG ink selection — mid-scale fills (#fca5a5, #4ade80, #f87171…)
// are too light for white text (measured 1.90:1 worst case). Pick dark or
// light ink by WCAG relative luminance of the fill.
function inkFor(hex) {
  if (typeof hex !== "string" || hex[0] !== "#" || hex.length < 7) return "#f8fafc";
  const lin = (v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const L = 0.2126 * lin(parseInt(hex.slice(1, 3), 16))
          + 0.7152 * lin(parseInt(hex.slice(3, 5), 16))
          + 0.0722 * lin(parseInt(hex.slice(5, 7), 16));
  return L > 0.19 ? "#0b0f14" : "#f8fafc";
}

const CHIPS_PER_ROW = 4, MAX_ROWS = 3, MAX_BOXES = 10; /* quiet-mode defaults: 12 heroes */
const sum = (a, f) => (Array.isArray(a) ? a.reduce((s, x) => s + (f ? (Number(f(x)) || 0) : (Number(x) || 0)), 0) : 0);

function getStoredNum(key, fallback) {
  try {
    const val = localStorage.getItem(key);
    if (val === null) return fallback;
    if (typeof val !== "string" || !val.trim()) return null;
    const parsed = Number(val);
    return Number.isFinite(parsed) ? parsed : null;
  } catch(e) {
    return fallback;
  }
}

const SIZING_INPUT_RULES = {
  capital: { key: "satmaps_user_capital", fallback: 150000, min: 0, exclusiveMin: true, max: Infinity, label: "Capital" },
  riskPct: { key: "satmaps_user_risk_pct", fallback: 2.0, min: 0.1, max: 10, label: "Risk %" },
  maxExpPct: { key: "satmaps_max_exp", fallback: 25.0, min: 5, max: 100, label: "Max exposure %" },
};
const SIZING_INPUTS = {};
function parseSizingInput(name, raw) {
  const rule = SIZING_INPUT_RULES[name];
  if (!rule) return { value: null, error: "Unknown sizing input." };
  if ((typeof raw !== "number" && typeof raw !== "string") || !String(raw).trim())
    return { value: null, error: `${rule.label} is missing — position size withheld.` };
  const value = Number(raw);
  if (!Number.isFinite(value)) return { value: null, error: `${rule.label} is not a finite number — position size withheld.` };
  if ((rule.exclusiveMin ? value <= rule.min : value < rule.min) || value > rule.max) {
    const domain = rule.exclusiveMin ? `greater than ${rule.min}` : `between ${rule.min} and ${rule.max}`;
    return { value: null, error: `${rule.label} must be ${domain} — position size withheld.` };
  }
  return { value, error: null };
}
function readSizingInput(name) {
  const rule = SIZING_INPUT_RULES[name];
  let raw = null;
  try { raw = localStorage.getItem(rule.key); } catch (e) {}
  const result = raw === null ? { value: rule.fallback, error: null } : parseSizingInput(name, raw);
  SIZING_INPUTS[name] = { raw: raw === null ? String(rule.fallback) : raw, error: result.error };
  return result.value;
}
function updateSizingInputStatus() {
  const node = document.getElementById("sizing-input-status");
  if (!node) return;
  const errors = Object.values(SIZING_INPUTS).map((entry) => entry && entry.error).filter(Boolean);
  node.textContent = errors.length ? `Position sizing withheld: ${errors.join(" ")}` : "";
}
function commitSizingInput(name, raw, shouldRender = true) {
  const rule = SIZING_INPUT_RULES[name];
  const result = parseSizingInput(name, raw);
  STATE[name] = result.value;
  SIZING_INPUTS[name] = { raw: String(raw), error: result.error };
  try { localStorage.setItem(rule.key, String(raw)); } catch (e) {}
  updateSizingInputStatus();
  if (shouldRender) renderRadar();
  return result;
}

// Words/Numbers was a presentation switch, not a distinct product mode. Keep
// one plain-language interface and retire either legacy preference value.
function migrateLegacyDisplayMode() {
  try {
    const saved = localStorage.getItem("satmaps_mode");
    if (saved === "beginner" || saved === "pro") localStorage.setItem("satmaps_mode", "plain");
  } catch (e) {}
  return "beginner"; // Existing renderers use this internal token for plain labels.
}

const STATE = {
  mode: migrateLegacyDisplayMode(),
  showBadges: (function(){ try { return localStorage.getItem("satmaps_show_badges") === "1"; } catch(e){ return false; } })(),
  beginnerStep: "s1",
  bShowFilter: "all",
  bSectorFilter: "",
  bSortFilter: "winners",
  watchlist: JSON.parse(localStorage.getItem("satmaps_watchlist") || "[]"),
  // G48: played-out criterion for setup lifecycle stages (backend default ema10)
  lifecycle: (function(){
    try { return JSON.parse(localStorage.getItem("satmaps_lc")) || { criterion: "ema10", n: 10 }; }
    catch(e) { return { criterion: "ema10", n: 10 }; }
  })(),
  // S-14c: the Settings → Display & Risk "Default window" persists (satmaps_period).
  period: getStoredNum("satmaps_period", 1),
  inset: false,
  // The last Explore view is remembered in localStorage (`satmaps_view`). A
  // first load or a Tonight route opens on Cards.
  view: (function () {
    // The owner's 2026-09-26 instruction: the CARDS are the hero. The treemap is the
    // alternate, one click away - not the landing screen.
    // Measured 2026-09-26: this line read `if (!stored) return "map"; return
    // stored === "cards" ? "map" : stored;` - i.e. the stored `cards` view was
    // REWRITTEN to `map` on every load, so a viewer who picked cards got the
    // treemap back, and a first-time viewer got the treemap too. That single
    // conditional is why the cards upgrade was never visible.
    try {
      const screen = localStorage.getItem("satmaps_screen");
      const stored = localStorage.getItem("satmaps_view");
      if (!screen || screen === "today") return "cards";
      if (!stored) return "cards";
      return stored === "classic" ? "cards" : stored;
    } catch (e) { return "cards"; }
  })(),
  sector: "",
  industry: "",
  universe: "all",
  showEtf: false,
  themeSort: "auto",
  themeSortAsc: false,
  colorMode: "return",
  selectedSymbol: null,
  isReplaying: false,
  replayIdx: null,
  replayActive: false,
  search: "",
  minAdtv: 2.0,
  liqMode: "hide",
  matrixGrain: "industry",
  matrixSort: "rankRs63",
  matrixSortAsc: true,
  capital: readSizingInput("capital"),
  riskPct: readSizingInput("riskPct"),
  maxExpPct: readSizingInput("maxExpPct"),
  // Phase 2b (guide §2.2 / master §2.5): the risk profile is the OWNER's choice,
  // persisted in localStorage — the tool never picks it. 'standard' (default):
  // 2% per trade, 8% max open risk. 'aggressive': 2–3% per trade, +0.5 ADR on every
  // entry band, +1 ADR on the stop bands, 12% max open risk. Change it with
  // setRiskProfile('aggressive') from the console until a control ships.
  riskProfile: (function () { try { return localStorage.getItem("satmaps_risk_profile") || "standard"; } catch (e) { return "standard"; } })(),
  maxOpenRisk: (function () { try { return localStorage.getItem("satmaps_risk_profile") === "aggressive" ? 12 : 8; } catch (e) { return 8; } })(),
  hideCarriedOver: false,
  radarShowAll: { ep: false, ipo: false, pullback: false, squeeze: false },
  focusedRadarIndex: -1,
  // T3 Track-record tab: the tier chip filter + the selected day (picker is newest-first).
  trackTier: "all",
  trackDay: null
};

const FIELDS = { 1: "c", 3: "c3", 5: "c5", 7: "c7", 14: "c14", 21: "c21", 63: "c63", 126: "c126" };
const PERIOD_LABEL = { 1: "today", 3: "3 sessions", 5: "5 sessions", 7: "7 sessions", 14: "14 sessions", 21: "1 month", 63: "3 months", 126: "6 months" };
const valueOf = (r, period) => r[FIELDS[period] || "c"];
const periodLabel = () => PERIOD_LABEL[STATE.period] || `${STATE.period} sessions`;

const SECTOR_COLOURS = ["#5b8fd6","#e8a33d","#4ade80","#c084fc","#f87171","#22d3ee","#facc15",
                        "#fb923c","#a3e635","#f472b6","#38bdf8","#94a3b8","#2dd4bf","#fdba74"];
const sectorColour = (() => {
  const map = new Map();
  return (name) => {
    if (!map.has(name)) map.set(name, SECTOR_COLOURS[map.size % SECTOR_COLOURS.length]);
    return map.get(name);
  };
})();

function filteredRows() {
  return allActiveRows().filter((r) => {
    if (STATE.universe === "fno" && !r.fno) return false;
    if (STATE.universe === "cash" && (r.fno || r.etf)) return false;
    if (STATE.universe === "ipo" && !r.ipo) return false;
    if (STATE.sector && (r.sector || "(no sector)") !== STATE.sector) return false;
    if (STATE.industry && r.ind !== STATE.industry) return false;
    if (STATE.minAdtv && STATE.liqMode === "hide" && r.adtvCr !== null && r.adtvCr !== undefined && r.adtvCr < STATE.minAdtv) return false; // W15-D3: null is unknown, not zero
    if (STATE.search) {
      const q = STATE.search.toLowerCase();
      const match = (r.s && r.s.toLowerCase().includes(q)) ||
                    (r.ind && r.ind.toLowerCase().includes(q)) ||
                    (r.sub && r.sub.toLowerCase().includes(q)) ||
                    (r.sector && r.sector.toLowerCase().includes(q));
      if (!match) return false;
    }
    // These quick filters apply to the one default interface and do not change
    // the shared universe filters above.
    if (STATE.bShowFilter === "fno" && !r.fno) return false;
    if (STATE.bShowFilter === "coiled" && !r.tight && (r.rmv === null || r.rmv === undefined || r.rmv > 15.0)) return false;
    if (STATE.bShowFilter === "rvol" && (r.rvol20 || 0) < 2.0) return false;
    if (STATE.bSectorFilter && (r.sector || "(no sector)") !== STATE.bSectorFilter) return false;
    return true;
  });
}

function populateFilters() {
  const allRows = allActiveRows();
  const sectors = [...new Set(allRows.map((r) => r.sector || "(no sector)"))].sort();
  const secSel = document.getElementById("filter-sector");
  const indSel = document.getElementById("filter-industry");
  secSel.innerHTML = `<option value="">all sectors</option>` +
    sectors.map((s) => `<option value="${s}">${s}</option>`).join("");
  const industries = [...new Set(allRows
    .filter((r) => !STATE.sector || (r.sector || "(no sector)") === STATE.sector)
    .map((r) => r.ind))].sort();
  indSel.innerHTML = `<option value="">all industries</option>` +
    industries.map((s) => `<option value="${s}">${s}</option>`).join("");
  secSel.value = STATE.sector;
  indSel.value = STATE.industry;
}

let BUBBLES = [];

// LuxAlgo Candlestick Chart Engine

// G30: scenario cursor — moving the pointer over the drawer chart prices a
// hypothetical entry at the hovered level and shows the rupee loss if the
// row's own plan stop (base low) is hit, at the current sizing settings.
function wireScenarioCursor() {
  const container = document.getElementById("lux-chart-container");
  const out = document.getElementById("d-scenario");
  if (!container || !out || container.dataset.scenarioWired) return;
  container.dataset.scenarioWired = "1";
  container.addEventListener("pointermove", (ev) => {
    const r = allActiveRows().find((x) => x.s === STATE.selectedSymbol);
    if (!r || r.px == null) { out.hidden = true; return; }
    const rect = container.getBoundingClientRect();
    if (rect.height <= 0) return;
    const y = Math.min(1, Math.max(0, (ev.clientY - rect.top) / rect.height));
    const band = Math.max(r.px * 0.08, 1);
    const entryPx = r.px + band * (0.5 - y) * 2; // top of chart -> higher entry
    // Phase 2b: the stop comes from the row's plan (computeLevels), not from the
    // store box, and a wide stop is graded rather than treated as "no stop".
    const planRow = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
    if (!planRow) {
      out.hidden = false;
      out.textContent = "No plan is available for this name. Loss at the stop cannot be measured.";
      return;
    }
    if (planRow.stopBand === "refuse") {
      out.hidden = false;
      out.textContent = `${planRow.refuseReason} · ${window.planSizingInputsLine(planRow)}`;
      return;
    }
    const stopPx = planRow.stop;
    const lv = computeLevels({ pivot: entryPx, stop: stopPx, capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
    out.hidden = false;
    if (!lv || lv.stopBand === "refuse" || !lv.shares) {
      out.textContent = lv && lv.refuseReason ? `${lv.refuseReason} · ${window.planSizingInputsLine(lv)}` : `Entry price ₹${entryPx.toFixed(1)} is at or below stop price ₹${stopPx.toFixed(1)}. No long position size is available.`;
      return;
    }
    const pctCap = (lv.riskRupees / Number(STATE.capital)) * 100;
    out.innerHTML = `Entry <b>₹${entryPx.toFixed(1)}</b> (${lv.shares} shares) · stop <b>₹${stopPx.toFixed(1)}</b> → possible loss <b>₹${lv.riskRupees.toFixed(0)}</b> if stop hits (${pctCap.toFixed(1)}% of capital) · ${window.planSizingInputsLine(lv)}`;
  });
  container.addEventListener("pointerleave", () => { out.hidden = true; });
}

function drawLuxChart(r) {
  const container = document.getElementById("lux-chart-container");
  if (!container || !window.SatMapsTVChart) return;
  if (!DRAWER_TV_CHART) {
    DRAWER_TV_CHART = new window.SatMapsTVChart(container, { isWorkspace: false, isDrawer: true });
  }
  const candles = getStockCandles(r);
  DRAWER_TV_CHART.renderStock(r, candles, DATA.sessionDates || []);
  try { wireScenarioCursor(); } catch (e) {}
}

let __drawerLastFocus = null;

function renderAnalogsStrip(sym) {
  const wrap = document.getElementById("d-analogs");
  const list = document.getElementById("d-analogs-list");
  if (!wrap || !list) return;
  const items = (DATA.analogs && DATA.analogs[sym]) || [];
  if (!items.length) { wrap.hidden = true; list.innerHTML = ""; return; }
  wrap.hidden = false;
  list.innerHTML = items.map((a) => {
    const fwd = (a.fwd10 == null) ? "—" : `${a.fwd10 >= 0 ? "+" : ""}${a.fwd10.toFixed(1)}% / 10d`;
    const fwdCls = (a.fwd10 == null) ? "" : (a.fwd10 >= 0 ? "fwd-up" : "fwd-down");
    const tags = (a.setups && a.setups.length) ? a.setups.join(", ") : "";
    return `<div class="analog-row"><span>${a.date}</span><b>${a.s}</b><span class="muted">${tags}</span><span class="${fwdCls}">${fwd}</span></div>`;
  }).join("");
}


/* BUG G32 2026-09-18 — PNG export of stock-story card */
function exportStockStoryPng() {
  const sym = STATE.selectedSymbol;
  if (!sym) return;
  const r = allActiveRows().find((x) => x.s === sym) || (DATA.etfRows && DATA.etfRows.find((x) => x.s === sym));
  if (!r) return;
  const w = 720, h = 420;
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  const ctx = cv.getContext("2d");
  ctx.fillStyle = "#0b1118";
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = "rgba(148,163,184,0.25)";
  ctx.strokeRect(12, 12, w - 24, h - 24);
  ctx.fillStyle = "#e2e8f0";
  ctx.font = "700 28px Inter, Segoe UI, sans-serif";
  ctx.fillText(r.s, 36, 56);
  const axisInk = getComputedStyle(document.documentElement);
  ctx.fillStyle = (document.documentElement.getAttribute("data-theme") === "signal"
    ? axisInk.getPropertyValue("--sig-ink") : axisInk.getPropertyValue("--ink-1")).trim() || "#121212";
  ctx.font = "12px Inter, Segoe UI, sans-serif";
  ctx.fillText(`${r.ind || ""} · ${r.sub || ""}`, 36, 78);
  ctx.fillStyle = "#f8fafc";
  ctx.font = "600 22px JetBrains Mono, Consolas, monospace";
  const px = (r.px != null) ? `₹${r.px.toFixed(2)}` : "—";
  const chg = (r.c != null) ? `${r.c >= 0 ? "+" : ""}${r.c.toFixed(2)}%` : "—";
  ctx.fillText(`${px}   ${chg}`, 36, 120);
  const stopEl = document.getElementById("tp-stop");
  const pivEl = document.getElementById("tp-pivot");
  const tgtEl = document.getElementById("tp-target");
  ctx.fillStyle = "#94a3b8";
  ctx.font = "12px Inter, Segoe UI, sans-serif";
  ctx.fillText("Trade plan", 36, 160);
  ctx.fillStyle = "#cbd5e1";
  ctx.font = "14px JetBrains Mono, Consolas, monospace";
  ctx.fillText(`Pivot ${pivEl ? pivEl.textContent : "—"}`, 36, 184);
  ctx.fillText(`Stop  ${stopEl ? stopEl.textContent : "—"}`, 36, 208);
  ctx.fillText(`Target ${tgtEl ? tgtEl.textContent : "—"}`, 36, 232);
  const analogs = (DATA.analogs && DATA.analogs[sym]) || [];
  if (analogs.length) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px Inter, Segoe UI, sans-serif";
    ctx.fillText("Analogs (fwd ~10d)", 36, 270);
    ctx.font = "13px JetBrains Mono, Consolas, monospace";
    analogs.slice(0, 3).forEach((a, i) => {
      const fwd = (a.fwd10 == null) ? "—" : `${a.fwd10 >= 0 ? "+" : ""}${a.fwd10.toFixed(1)}%`;
      ctx.fillStyle = (a.fwd10 != null && a.fwd10 >= 0) ? "#34d399" : "#f87171";
      ctx.fillText(`${a.date}  ${a.s}  ${fwd}`, 36, 294 + i * 22);
    });
  }
  ctx.fillStyle = "#64748b";
  ctx.font = "11px Inter, Segoe UI, sans-serif";
  ctx.fillText(`SatMaps · ${DATA.session || ""} · not advice`, 36, h - 28);
  cv.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `satmaps_${sym}_${DATA.session || "session"}.png`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }, "image/png");
}
function wireStoryPngExport() {
  const btn = document.getElementById("btn-export-story-png");
  if (!btn || btn.dataset.wired) return;
  btn.dataset.wired = "1";
  btn.addEventListener("click", exportStockStoryPng);
}

/* Risk/reward bar (owner 2026-09-28, spec §6.2 "Chart weight + risk bar"): replaces
   the floating-tick price ruler (thin baseline + labels that could overlap and had
   to stack onto a "row2" to avoid clipping). This reads the SAME lv fields as before
   (lv.stop, lv.entryPrice, lv.target via planTargetState, lv.riskRupees, lv.rr,
   lv.px) — no new maths, no plan/level changes, values only. */
function paintPriceRuler(lv, hostEl, gated) {
  const host = hostEl || document.getElementById("d-price-ruler");
  if (!host) return;
  const drawerHost = !hostEl || host.id === "d-price-ruler";
  if (drawerHost) {
    const chartWrap = document.getElementById("drawer-chart-wrap");
    if (chartWrap && host.previousElementSibling !== chartWrap) chartWrap.insertAdjacentElement("afterend", host);
  }
  host.replaceChildren();
  if (!lv || !isFinite(Number(lv.stop)) || !isFinite(Number(lv.entryPrice))) {
    host.textContent = "Price scale is not available. Entry price or stop price is missing.";
    return;
  }
  const stop = Number(lv.stop);
  const entry = Number(lv.entryPrice);
  const st = (typeof planTargetState === "function") ? planTargetState(lv) : { state: "none", target: null };
  const hasTarget = st.target !== null && st.target !== undefined && isFinite(st.target);
  const targetRaw = hasTarget ? Number(st.target) : null;
  const riskSpan = Math.abs(entry - stop) || 1;
  // No target: mirror the risk segment's width past the entry so the hatched
  // "no target" region reads as a real, sized region rather than a sliver — it is
  // explicitly labelled, never a guessed price.
  const hi = hasTarget ? Math.max(stop, entry, targetRaw) : Math.max(stop, entry) + riskSpan;
  const lo = Math.min(stop, entry, hasTarget ? targetRaw : stop);
  const span = (hi - lo) || 1;
  const pct = (v) => ((v - lo) / span) * 100;

  const pxVal = (lv.px !== null && lv.px !== undefined && isFinite(Number(lv.px))) ? Number(lv.px) : null;
  const executableSize = !gated && lv.stopBand !== "refuse" && Number.isFinite(Number(lv.shares)) && Number(lv.shares) > 0;

  if (drawerHost) {
    const cap = document.createElement("p");
    cap.className = "sig-ruler-caption";
    cap.textContent = "Risk and reward" + (!executableSize ? " · position size withheld" : "") + (pxVal !== null ? ` · ▼ last close ₹${pxVal.toFixed(2)}` : "");
    host.appendChild(cap);
  }
  const wrap = document.createElement("div");
  wrap.className = "sig-ruler";
  wrap.setAttribute("role", "img");

  const perShareRisk = (lv.riskPerShare !== null && lv.riskPerShare !== undefined && Number.isFinite(Number(lv.riskPerShare)))
    ? Number(lv.riskPerShare) : null;
  wrap.setAttribute("data-sizing-status", executableSize ? "sized" : "withheld");
  wrap.setAttribute("aria-label",
    `stop ₹${stop.toFixed(2)}, entry ₹${entry.toFixed(2)}` +
    (hasTarget ? `, target ₹${targetRaw.toFixed(2)}` : ", no target") +
    (pxVal !== null ? `, last close ₹${pxVal.toFixed(2)}` : "") +
    (executableSize ? ", position sizing available" : ", position sizing withheld; no position-risk cash amount shown"));
  host.appendChild(wrap);

  if (pxVal !== null) {
    const closeMark = document.createElement("div");
    closeMark.className = "sig-ruler-close";
    closeMark.style.left = Math.max(0, Math.min(100, pct(pxVal))) + "%";
    closeMark.innerHTML = `<i class="sig-ruler-close-tri" aria-hidden="true">&#9660;</i><span class="sig-ruler-close-px">₹${pxVal.toFixed(2)}</span>`;
    wrap.appendChild(closeMark);
  }

  const track = document.createElement("div");
  track.className = "sig-ruler-track";
  wrap.appendChild(track);

  const entryPct = pct(entry);
  const stopPct = pct(stop);
  const riskLeft = Math.min(stopPct, entryPct);
  const riskWidth = Math.abs(entryPct - stopPct);
  const riskRupees = (lv.riskRupees !== null && lv.riskRupees !== undefined && isFinite(Number(lv.riskRupees))) ? Number(lv.riskRupees) : null;
  const riskLabel = executableSize && riskRupees !== null
    ? `−₹${Math.round(riskRupees)} · 1R`
    : (perShareRisk !== null ? `−₹${perShareRisk.toFixed(2)} per share · one risk unit (1R)` : "Risk unavailable");
  const riskNarrow = riskWidth < 14;
  const riskSeg = document.createElement("div");
  riskSeg.className = "sig-ruler-seg sig-ruler-risk" + (executableSize ? "" : " is-sizing-withheld");
  riskSeg.style.left = riskLeft + "%";
  riskSeg.style.width = riskWidth + "%";
  if (!riskNarrow) riskSeg.innerHTML = `<span class="sig-ruler-seg-label">${riskLabel}</span>`;
  track.appendChild(riskSeg);
  if (riskNarrow) wrap.appendChild(belowLabel(riskLeft + riskWidth / 2, riskLabel, "is-risk"));

  if (hasTarget) {
    const targetPct = pct(targetRaw);
    const left2 = Math.min(entryPct, targetPct);
    const width2 = Math.abs(targetPct - entryPct);
    const rr = (lv.rr !== null && lv.rr !== undefined && isFinite(Number(lv.rr))) ? Number(lv.rr) : null;
    const rewardRupees = (executableSize && riskRupees !== null && rr !== null) ? riskRupees * rr : null;
    const rewardLabel = rewardRupees !== null ? `+₹${Math.round(rewardRupees)} · ${rr.toFixed(1)}R`
      : (rr !== null ? `+${rr.toFixed(1)}R/sh` : "Reward unavailable");
    const rewardNarrow = width2 < 14;
    const rewardSeg = document.createElement("div");
    rewardSeg.className = "sig-ruler-seg sig-ruler-reward" + (executableSize ? "" : " is-sizing-withheld");
    rewardSeg.style.left = left2 + "%";
    rewardSeg.style.width = width2 + "%";
    if (!rewardNarrow) rewardSeg.innerHTML = `<span class="sig-ruler-seg-label">${rewardLabel}</span>`;
    track.appendChild(rewardSeg);
    if (rewardNarrow) wrap.appendChild(belowLabel(left2 + width2 / 2, rewardLabel, "is-reward"));
  } else {
    const left2 = entryPct;
    const width2 = Math.max(0, 100 - entryPct);
    const noTgt = document.createElement("div");
    noTgt.className = "sig-ruler-seg sig-ruler-notarget";
    noTgt.style.left = left2 + "%";
    noTgt.style.width = width2 + "%";
    noTgt.innerHTML = `<span class="sig-ruler-seg-label">no target</span>`;
    track.appendChild(noTgt);
  }

  const divider = document.createElement("div");
  divider.className = "sig-ruler-entry";
  divider.style.left = entryPct + "%";
  divider.title = `entry ₹${entry.toFixed(2)}`;
  track.appendChild(divider);

  function belowLabel(centerPct, text, cls) {
    const below = document.createElement("div");
    below.className = "sig-ruler-below-label " + cls;
    below.style.left = Math.max(0, Math.min(100, centerPct)) + "%";
    below.innerHTML = `<i class="sig-ruler-leader" aria-hidden="true"></i><span>${text}</span>`;
    return below;
  }

  const note = document.createElement("p");
  note.className = "sig-ruler-note";
  if (!hasTarget) note.textContent = "Target price is not available.";
  else if (st.state === "passed") note.textContent = "Price is above the target.";
  else if (st.entry != null && targetRaw < st.entry) note.textContent = "Target price is below entry price.";
  else note.textContent = "";
  if (gated) note.textContent = [note.textContent, "Size uses saved settings for comparison only. The entry check is not met; this is not an order."].filter(Boolean).join(" ");
  if (note.textContent) host.appendChild(note);

  /* Keep price + R labels inside the host chrome (Plans tonight spill fix).
     Absolute centered labels on left-edge segments used to paint past the card
     border. Visual only — no level maths change. attr-satmaps-chip-rail-20260928-001 */
  try {
    const clampRulerLabels = () => {
      const box = wrap.getBoundingClientRect();
      if (!box.width) return;
      const nodes = wrap.querySelectorAll(".sig-ruler-seg-label, .sig-ruler-below-label, .sig-ruler-close");
      nodes.forEach((el) => {
        const r = el.getBoundingClientRect();
        if (!r.width) return;
        let dx = 0;
        if (r.left < box.left + 2) dx = (box.left + 2) - r.left;
        else if (r.right > box.right - 2) dx = (box.right - 2) - r.right;
        if (!dx) return;
        const prev = el.style.transform || "";
        if (/translateX\(/i.test(prev)) {
          el.style.transform = prev.replace(/translateX\(([^)]*)\)/i, (_, inner) => {
            const base = inner.includes("%") ? inner : (inner.trim() || "-50%");
            return "translateX(calc(" + base + " + " + dx + "px))";
          });
        } else {
          el.style.transform = "translateX(calc(-50% + " + dx + "px))";
        }
      });
    };
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(clampRulerLabels);
    else clampRulerLabels();
  } catch (e) { /* visual clamp must never break the plan card */ }
}


/* §4.4 drawer ticket marks: display only; magnitudes come from the already
   computed plan/row. No bar is drawn when its required source is absent. */
function mountDrawerPlanGraphics(lv, row, state) {
  const values = ["d-plan-entry-val", "d-plan-stop-val", "d-plan-size-val", "d-plan-exit-val"]
    .map((id) => document.getElementById(id));
  values.forEach((el) => { const old = el && el.querySelector(":scope > .ticket-viz"); if (old) old.remove(); });
  if (!lv) {
    if (values[0]) addViz(values[0], "Entry unavailable", null, "No published entry levels in this payload.", false);
    if (values[2]) addViz(values[2], "Sizing unavailable", null,
      "No position size was calculated because this payload has no published plan levels.", true);
    return;
  }
  if ((state && state.gated) || lv.stopBand === "refuse") {
    if (state && state.gated) {
      const gateCopy = String(state.entryCopy || "").replace(/^withheld\s*[—-]\s*/i, "").trim();
      const dist = lv.distAdr !== null && lv.distAdr !== undefined && Number.isFinite(Number(lv.distAdr)) ? Number(lv.distAdr) : null;
      const clRange = row.clRange !== null && row.clRange !== undefined && Number.isFinite(Number(row.clRange)) ? Number(row.clRange) : null;
      if (dist !== null) {
        const position = Math.max(0, Math.min(100, 50 - dist / 4 * 50));
        const direction = dist < 0 ? "above trigger" : "below trigger";
        addViz(values[0], "Close ↔ trigger · context only · ±4 ADR", position,
          `${Math.abs(dist).toFixed(2)} ADR ${direction}${Math.abs(dist) > 4 ? " · beyond scale" : ""} · this reference does not indicate that the gate passed.`, false, "is-entry");
      }
      if (clRange !== null) {
        const percent = clRange * 100;
        addViz(values[0], "Close location · bar-range context only", percent,
          `${percent.toFixed(0)}% of the published high-low range · context only, not the gate verdict.`, false, "is-close");
      }
      addViz(values[0], "Entry · gate closed", null,
        gateCopy || "The published entry gate is not passed.", true);
    } else {
      addViz(values[0], "Entry · unavailable", null,
        "This entry is not actionable; the plan refusal is shown on the Stop or Size axis.", true);
    }
    const hasLiqCapacity = lv.sharesLiq !== null && lv.sharesLiq !== undefined && Number.isFinite(Number(lv.sharesLiq));
    const adtvCapacity = hasLiqCapacity
      ? `Configured ADTV cap permits ${Number(lv.sharesLiq)} shares${Number.isFinite(Number(lv.liqCapPct)) ? ` at ${Number(lv.liqCapPct)}% of 20-day turnover` : ""}; this is not an executable position size while the plan is blocked.`
      : "ADTV share capacity unavailable; no position size is displayed while the plan is blocked.";
    const refusal = lv.stopBand === "refuse" ? String(lv.refuseReason || "Plan refused by the current engine rule.") : "";
    const refusalFlags = Array.isArray(lv.flags) ? lv.flags : [];
    const structuralRefusal = refusalFlags.includes("refuse-stop-too-wide");
    const hasStopDistance = lv.stopPct !== null && lv.stopPct !== undefined && Number.isFinite(Number(lv.stopPct));
    const hasStopAdr = lv.stopAdr !== null && lv.stopAdr !== undefined && Number.isFinite(Number(lv.stopAdr));
    const stopReference = [
      hasStopDistance ? `${Number(lv.stopPct).toFixed(1)}% from plan entry` : "stop distance unavailable",
      hasStopAdr ? `${Number(lv.stopAdr).toFixed(2)} ADR${Number(lv.stopAdr) > 4 ? " · beyond scale" : ""}` : "ADR distance unavailable",
      "plan is not executable; this is not an active stop order"
    ].join(" · ");
    const stopReferenceWidth = hasStopAdr ? Math.max(0, Math.min(100, Number(lv.stopAdr) / 4 * 100)) : null;
    const capMismatch = refusalFlags.includes("refuse-illiquid") && hasLiqCapacity && Number(lv.sharesLiq) > 0;
    const sizingState = state && state.gated ? "the entry gate is closed" : "the published plan is refused";
    const sizeDetail = `No executable share quantity while ${sizingState}. ${adtvCapacity}`
      + (capMismatch ? " The current engine refusal does not reconcile with the reported ADTV share capacity; the sizing reason requires review." : "");
    if (structuralRefusal) {
      addViz(values[1], "Stop · structural refusal", null, refusal, true);
      if (stopReferenceWidth !== null) addViz(values[1], "Stop distance · reference only · 0–4 ADR", stopReferenceWidth, stopReference, false, "is-stop-reference");
      else addViz(values[1], "Stop distance · reference only", null, stopReference, false);
    } else {
      addViz(values[1], stopReferenceWidth === null ? "Stop · reference only" : "Stop distance · reference only · 0–4 ADR",
        stopReferenceWidth, stopReference, false, stopReferenceWidth === null ? undefined : "is-stop-reference");
    }
    addViz(values[2], "Size · withheld / capacity only", null, sizeDetail, false);
  } else {
    const dist = lv.distAdr !== null && lv.distAdr !== undefined && Number.isFinite(Number(lv.distAdr)) ? Number(lv.distAdr) : null;
    const distPos = dist === null ? null : Math.max(0, Math.min(100, 50 - dist / 4 * 50));
    const direction = dist === null ? "" : (dist < 0 ? "above trigger" : "below trigger");
    addViz(values[0], "Close ↔ trigger · ±4 ADR scale", distPos,
      dist === null ? "Trigger distance unavailable · ADR unavailable." : `${Math.abs(dist).toFixed(2)} ADR ${direction}${Math.abs(dist) > 4 ? " · beyond scale" : ""}`, false, "is-entry");
    const stopAdr = lv.stopAdr !== null && lv.stopAdr !== undefined && Number.isFinite(Number(lv.stopAdr)) ? Number(lv.stopAdr) : null;
    const stopPct = lv.stopPct !== null && lv.stopPct !== undefined && Number.isFinite(Number(lv.stopPct)) ? Number(lv.stopPct) : null;
    const stopWidth = stopAdr === null ? null : Math.max(0, Math.min(100, stopAdr / 4 * 100));
    addViz(values[1], "Stop distance · red bar / 0–4 ADR", stopWidth,
      `${stopPct === null ? "Stop percent unavailable" : `${stopPct.toFixed(1)}% from entry`}${stopAdr === null ? " · ADR unavailable" : ` · ${stopAdr.toFixed(2)} ADR${stopAdr > 4 ? " · beyond scale" : ""}`}`, false, "is-stop");
    const capital = Number(STATE && STATE.capital);
    const riskPct = Number(STATE && STATE.riskPct);
    const risk = lv.riskRupees !== null && lv.riskRupees !== undefined ? Number(lv.riskRupees) : NaN;
    const budget = Number.isFinite(capital) && capital > 0 && Number.isFinite(riskPct) && riskPct > 0 ? capital * riskPct / 100 : null;
    const riskWidth = budget !== null && Number.isFinite(risk) && risk >= 0 ? Math.max(0, Math.min(100, risk / budget * 100)) : null;
    const riskLabel = riskWidth === null ? "Risk budget unavailable" : `${formatRupees(risk)} / ${formatRupees(budget)} risk budget${risk > budget ? " · over budget" : ""}`;
    const shares = lv.shares !== null && lv.shares !== undefined && Number.isFinite(Number(lv.shares)) ? `${Number(lv.shares)} shares` : "shares unavailable";
    addViz(values[2], `${shares} · risk used / budget · ${window.planSizingInputsLine(lv)}`, riskWidth, riskLabel, false, "is-risk");
  }
  if (values[3] && !(state && state.gated) && lv.stopBand !== "refuse") {
    const viz = document.createElement("div");
    viz.className = "ticket-viz ticket-exit-viz";
    const label = document.createElement("span");
    label.className = "ticket-viz-label";
    label.textContent = "Trade management steps · from the plan rule";
    const steps = document.createElement("div");
    steps.className = "ticket-exit-steps";
    const management = (typeof window.planManagementLine === "function") ? window.planManagementLine(lv) : "";
    const trail = management.match(/then ([^.]+)\.?/i);
    const labels = management ? ["At +1R · move stop to breakeven", trail ? trail[1] : "trail rule unavailable"] : ["rule unavailable"];
    labels.forEach((text) => {
      const tick = document.createElement("span");
      tick.textContent = text;
      steps.appendChild(tick);
    });
    viz.append(label, steps);
    values[3].insertBefore(viz, values[3].firstChild);
  }
  function addViz(host, title, pct, detail, zero, kind) {
    if (!host) return;
    const viz = document.createElement("div");
    viz.className = `ticket-viz${zero ? " ticket-zero" : ""}`;
    const label = document.createElement("span");
    label.className = "ticket-viz-label";
    label.textContent = title;
    viz.appendChild(label);
    if (pct !== null && pct !== undefined && Number.isFinite(pct)) {
      const track = document.createElement("div");
      track.className = `ticket-track ${kind || ""}`;
      track.setAttribute("aria-hidden", "true");
      const fill = document.createElement("i");
      fill.style.width = `${kind === "is-entry" ? Math.abs(pct - 50) : pct}%`;
      if (kind === "is-entry") fill.style.left = `${Math.min(pct, 50)}%`;
      track.appendChild(fill);
      if (kind === "is-close" || kind === "is-entry") {
        const marker = document.createElement("b");
        marker.style.left = `${pct}%`;
        track.appendChild(marker);
      }
      viz.appendChild(track);
    }
    const copy = document.createElement("span");
    copy.textContent = detail;
    viz.appendChild(copy);
    host.insertBefore(viz, host.firstChild);
  }
}

/* Screen 03 ticket: the visible cell is an 11px label and one 22px value.
   The methodology sentence stays on the cell title. Numbers are the plan's own. */
function presentSignalPlanTickets(lv, row, style) {
  if (document.documentElement.getAttribute("data-theme") !== "signal") return;
  const essay = (id) => {
    const span = document.getElementById(id);
    if (!span) return "";
    let text = "";
    span.childNodes.forEach((node) => { if (node.nodeType === 3) text += node.textContent; });
    return text.replace(/\s+/g, " ").trim();
  };
  const setCell = (id, label, value, title) => {
    const span = document.getElementById(id);
    if (!span) return;
    const line = span.closest(".d-plan-line");
    const labelEl = line && line.querySelector("b");
    if (labelEl) labelEl.textContent = label;
    span.textContent = value;
    if (line) line.title = title || value;
  };
  const entryEssay = essay("d-plan-entry-val");
  const stopEssay = essay("d-plan-stop-val");
  const sizeEssay = essay("d-plan-size-val");
  const exitEssay = essay("d-plan-exit-val");
  if (!lv) {
    setCell("d-plan-entry-val", "Entry", entryEssay || "—", entryEssay);
    setCell("d-plan-stop-val", "Stop", "—", stopEssay);
    setCell("d-plan-size-val", "Size", sizeEssay || "—", sizeEssay);
    setCell("d-plan-exit-val", "Exit", "—", exitEssay);
    return;
  }
  const withheld = /^withheld\b/i.test(entryEssay) || lv.stopBand === "refuse";
  const bound = (typeof window.planEntryBound === "function") ? window.planEntryBound(lv, style) : null;
  const entryLabel = bound && bound.word ? bound.word : "Entry";
  const entryPx = Number(lv.entryPrice);
  const rupee = (n) => "\u20b9" + Number(n).toFixed(2);
  const stopPx = Number(lv.stop);
  const stopPct = Number(lv.stopPct);
  const stopWhy = row && (row.stopReason || (row.epCatalyst ? "catalyst low" : (row.tight ? "pivot low" : "structure low")));
  const stopReason = /catalyst\s+low/i.test(String(stopWhy || "")) ? "catalyst-day low (lowest price that day)" : stopWhy;
  const stopLabel = stopReason ? "Stop (" + stopReason + ")" : "Stop";
  const stopValue = Number.isFinite(stopPx)
    ? rupee(stopPx) + (Number.isFinite(stopPct) ? " \u00b7 " + stopPct.toFixed(1) + "%" : "")
    : "—";
  const shares = Number(lv.shares);
  const risk = Number(lv.riskRupees);
  const sizeValue = Number.isFinite(shares)
    ? shares + " shares" + (Number.isFinite(risk) ? " \u00b7 risk " + formatRupees(risk) : "") + " · " + window.planSizingInputsLine(lv)
    : "—";
  setCell("d-plan-entry-val", withheld ? "Entry" : entryLabel, withheld ? "Withheld" : (Number.isFinite(entryPx) ? rupee(entryPx) : "—"), entryEssay);
  setCell("d-plan-stop-val", stopLabel, stopValue, stopEssay);
  setCell("d-plan-size-val", "Size", withheld ? `Withheld — ${lv.refuseReason} · ${window.planSizingInputsLine(lv)}` : (!Number.isFinite(shares) ? "—" : sizeValue), sizeEssay);
  const exitShown = (exitEssay || "—").replace(/^management:\s*/i, "");
  setCell("d-plan-exit-val", "Exit", withheld ? "—" : exitShown, exitEssay);
}

/* Close-location bar + ATR-extension gauge (handoff 7.1 b/c, visual only).
   Reads existing row fields only: clRange (0..1), atrp14 (% of price), ema20S
   series tail, px. No new maths in the engine. Missing -> literal unknown. */
function paintClRangeBar(r) {
  const host = document.getElementById("d-clrange");
  if (!host) return;
  host.replaceChildren();
  const wrap = document.createElement("div");
  wrap.className = "sig-clrange";
  const lab = document.createElement("div");
  lab.className = "sig-gauge-label";
  lab.textContent = "Close location";
  wrap.appendChild(lab);
  const cl = (r && r.clRange !== null && r.clRange !== undefined && isFinite(Number(r.clRange)))
    ? Number(r.clRange) : null;
  if (cl === null) {
    const track = document.createElement("div");
    track.className = "sig-clrange-track is-unknown";
    track.innerHTML = '<span class="sig-gauge-unknown">unknown</span>';
    wrap.appendChild(track);
    const note = document.createElement("div");
    note.className = "sig-gauge-note";
    note.textContent = "Today's high and low are not in this data.";
    wrap.appendChild(note);
    host.appendChild(wrap);
    return;
  }
  const pct = Math.max(0, Math.min(100, cl * 100));
  const track = document.createElement("div");
  track.className = "sig-clrange-track";
  track.setAttribute("role", "img");
  track.setAttribute("aria-label", "close at " + pct.toFixed(0) + "% of today's range (low=0, high=100)");
  const fill = document.createElement("div");
  fill.className = "sig-clrange-fill";
  fill.style.width = pct + "%";
  const mark = document.createElement("div");
  mark.className = "sig-clrange-mark";
  mark.style.left = pct + "%";
  track.appendChild(fill);
  track.appendChild(mark);
  wrap.appendChild(track);
  const ends = document.createElement("div");
  ends.className = "sig-clrange-ends";
  ends.innerHTML = "<span>low</span><span>" + pct.toFixed(0) + "% of range</span><span>high</span>";
  wrap.appendChild(ends);
  host.appendChild(wrap);
}

function paintAtrExtGauge(r) {
  const host = document.getElementById("d-atrext");
  if (!host) return;
  host.replaceChildren();
  const wrap = document.createElement("div");
  wrap.className = "sig-atrext";
  const lab = document.createElement("div");
  lab.className = "sig-gauge-label";
  lab.textContent = "Average true range extension";
  wrap.appendChild(lab);
  const px = (r && r.px !== null && r.px !== undefined && isFinite(Number(r.px))) ? Number(r.px) : null;
  const atrp = (r && r.atrp14 !== null && r.atrp14 !== undefined && isFinite(Number(r.atrp14))) ? Number(r.atrp14) : null;
  let ma = null;
  if (r && Array.isArray(r.ema20S) && r.ema20S.length) {
    const last = r.ema20S[r.ema20S.length - 1];
    if (last !== null && last !== undefined && isFinite(Number(last))) ma = Number(last);
  }
  if (px === null || atrp === null || atrp <= 0 || ma === null) {
    const track = document.createElement("div");
    track.className = "sig-atrext-track is-unknown";
    track.innerHTML = '<span class="sig-gauge-unknown">unknown</span>';
    wrap.appendChild(track);
    const note = document.createElement("div");
    note.className = "sig-gauge-note";
    note.textContent = "Price, 14-session average true range (%), or 20-session exponential moving average is missing.";
    wrap.appendChild(note);
    host.appendChild(wrap);
    return;
  }
  const atr = (atrp / 100) * px;
  const ext = (px - ma) / atr;
  const domain = 4;
  const clamped = Math.max(-domain, Math.min(domain, ext));
  const pct = ((clamped + domain) / (2 * domain)) * 100;
  const track = document.createElement("div");
  track.className = "sig-atrext-track";
  track.setAttribute("role", "img");
  track.setAttribute("aria-label",
    (ext >= 0 ? "+" : "") + ext.toFixed(1) + " ATR from 20-EMA (display)");
  const zero = document.createElement("div");
  zero.className = "sig-atrext-zero";
  const needle = document.createElement("div");
  needle.className = "sig-atrext-needle" + (ext >= 0 ? " is-up" : " is-down");
  needle.style.left = pct + "%";
  track.appendChild(zero);
  track.appendChild(needle);
  wrap.appendChild(track);
  const ends = document.createElement("div");
  ends.className = "sig-atrext-ends";
  ends.innerHTML = "<span>-4 ATR</span><span>20-EMA</span><span>+4 ATR</span>";
  wrap.appendChild(ends);
  const val = document.createElement("div");
  val.className = "sig-atrext-val";
  val.textContent = (ext >= 0 ? "+" : "") + ext.toFixed(1) + " ATR vs 20-EMA";
  wrap.appendChild(val);
  host.appendChild(wrap);
}


/* ── §6.2 stock-drawer multi-clock strip (D1a) ────────────────────────────────
   Four bar ticks for c7/c21/c63/c126 — same within-row encoding as the discovery
   strip glyph. Visual only; reads existing payload fields; missing windows hatch. */
function paintDrawerMultiClock(r) {
  const hostId = "d-multi-clock";
  let host = document.getElementById(hostId);
  const chartWrap = document.getElementById("drawer-chart-wrap");
  if (!host) {
    host = document.createElement("div");
    host.id = hostId;
    host.className = "drawer-clocks";
    host.setAttribute("data-el", "drawer-multi-clock");
    if (chartWrap && chartWrap.parentNode) {
      chartWrap.parentNode.insertBefore(host, chartWrap);
    } else {
      const drawer = document.getElementById("drawer");
      if (!drawer) return null;
      drawer.insertBefore(host, drawer.firstChild);
    }
  }
  if (!r) { host.innerHTML = ""; host.hidden = true; return host; }
  const wins = [
    ["c7", r.c7], ["c21", r.c21], ["c63", r.c63], ["c126", r.c126]
  ];
  const drawn = wins.filter(([, v]) => typeof v === "number" && isFinite(v));
  if (!drawn.length) {
    host.innerHTML = '<span class="drawer-clocks-empty muted">Return data for this name is not included.</span>';
    host.title = "c7/c21/c63/c126 not present on this row";
    host.hidden = false;
    return host;
  }
  const peak = Math.max.apply(null, drawn.map(([, v]) => Math.abs(v)));
  const tip = wins.map(([k, v]) => {
    if (typeof v === "number" && isFinite(v)) {
      return k + ": " + (v >= 0 ? "+" : "") + Number(v).toFixed(2) + "%";
    }
    return k + ": not carried";
  }).join(" · ");
  const bars = wins.map(([k, v]) => {
    const has = (typeof v === "number" && isFinite(v));
    const cls = "drawer-clock" + (has ? (v >= 0 ? " up" : " down") : " na");
    const h = (has && peak > 0) ? Math.max(3, Math.round(Math.abs(v) / peak * 18))
      : (has ? 3 : 8);
    const lab = '<span class="drawer-clock-lab">' + k.replace(/^c/, "") + "</span>";
    return '<span class="drawer-clock-cell" title="' + k + '">' +
      '<i class="' + cls + '" style="height:' + h + 'px" aria-hidden="true"></i>' + lab + "</span>";
  }).join("");
  host.innerHTML = '<div class="drawer-clocks-label">Returns by period</div><div class="drawer-clocks-bars">' + bars + "</div>";
  host.title = tip;
  host.hidden = false;
  return host;
}

function openDrawer(sym) {
  const r = allActiveRows().find((x) => x.s === sym) || (DATA.etfRows && DATA.etfRows.find((x) => x.s === sym));
  if (!r) return;
  STATE.selectedSymbol = sym;
  try { wireStoryPngExport(); } catch (e) {}
  try { renderAnalogsStrip(sym); } catch (e) {}
  if (typeof sendDynamicSubscribe === "function") sendDynamicSubscribe(sym);
  const d = document.getElementById("drawer");
  __drawerLastFocus = document.activeElement; // W15-E7
  setTimeout(() => { const c = document.getElementById("drawerclose"); if (c) c.focus(); }, 50);
  document.getElementById("d-symbol").textContent = r.s;
  document.getElementById("d-sub").textContent = `${r.ind} · ${r.sub}`;
  document.getElementById("d-price").textContent = (r.px !== null && r.px !== undefined) ? `₹${r.px.toFixed(2)}` : "—";
  const chgEl = document.getElementById("d-change");
  chgEl.textContent = r.c == null ? "—" : `${r.c >= 0 ? "+" : ""}${r.c.toFixed(2)}%`;
  chgEl.className = `d-val num ${r.c == null ? "" : (r.c >= 0 ? "up" : "down")}`;
  try { paintDrawerMultiClock(r); } catch (_) {}
  document.getElementById("d-turnover").textContent = `₹${r.t.toFixed(1)} Cr`;

  const dFam = document.getElementById("d-family");
  if (dFam) dFam.textContent = (r.setups && r.setups[0]) || r.planFamily || "MOMENTUM";
  paintSetupExplanation(r);
  // item 7 (owner-gate audit 2026-09-27): the header now reads the SAME rs63Pctile
  // TODAY's plan rows use, not the raw rs63/rs20 spread — a raw "RS 40" next to
  // TODAY's "top 6%" was two different numbers for one fact.
  const dRs = document.getElementById("d-rs");
  if (dRs) {
    const wordsRs = (typeof STATE !== "undefined" && STATE.mode === "beginner");
    if (isNum(r.rs63Pctile)) {
      const rp = Math.round(r.rs63Pctile);
      dRs.textContent = wordsRs ? `RS top ${Math.max(1, 100 - rp)}%` : `RS pct ${rp}`;
    } else {
      dRs.textContent = "RS —";
    }
  }
  const dInPlan = document.getElementById("d-in-plan");
  if (dInPlan) {
    if (r.inPlanSince) dInPlan.textContent = `· in plan since ${r.inPlanSince}${r.inPlanGain != null ? ` (${r.inPlanGain >= 0 ? '+' : ''}${r.inPlanGain}%)` : ''}`;
    else if (r.planDate) dInPlan.textContent = `· in plan since ${r.planDate}`;
    else dInPlan.textContent = "";
  }

  // Populate Benchmark HUD
  const bmEl = document.getElementById("d-bm-metric");
  if (bmEl) {
    if (r.rs63 !== null && r.rs63 !== undefined) {
      bmEl.textContent = `${r.rs63 >= 0 ? "+" : ""}${r.rs63.toFixed(1)}pp`;
      bmEl.className = `bm-hud-metric ${r.rs63 >= 0 ? "up" : "down"}`;
    } else {
      bmEl.textContent = "—";
      bmEl.className = "bm-hud-metric";
    }
  }

  const adtvEl = document.getElementById("d-adtv");
  if (adtvEl) {
    if (r.adtvCr !== null && r.adtvCr !== undefined) {
      const isThin = r.adtvCr < (STATE.minAdtv || 2.0);
      adtvEl.innerHTML = (r.adtvCr !== null && r.adtvCr !== undefined)
        ? `${fmtAdtv(r.adtvCr)}${isThin ? ' <span class="thin-tag">·thin</span>' : ''}`
        : `₹— Cr <span class="thin-tag" title="fewer than 21 sessions on the exchange">no ADTV yet</span>`; // W15-D5/D3
    } else {
      adtvEl.textContent = "—";
    }
  }
  document.getElementById("d-rvol").textContent = (r.rvol20 !== null && r.rvol20 !== undefined) ? `${r.rvol20}x` : "—";
document.getElementById("d-rvol").title = r.volCaveat ? "circuit day — volume not comparable to a normal session" : "";
  document.getElementById("d-deliv").textContent = (r.d !== null && r.d !== undefined) ? `${r.d.toFixed(1)}%` : "—";
  document.getElementById("d-reactor").innerHTML = (r.reactor !== null && r.reactor !== undefined) ? `${icon("bolt", 12)} ${r.reactor}` : "—";

  // G57: past abnormal-activity sessions as text-labelled markers under the
  // reactor pill — the quiet-base -> footprint -> breakout sequence, visible.
  const rStrip = document.getElementById("d-reactor-strip");
  if (rStrip) {
    const hist = Array.isArray(r.reactorHist) ? r.reactorHist : [];
    if (hist.length) {
      const dirWord = { A: "accumulation-like (strength into close)", D: "distribution-like (fade into close)", U: "direction unresolved" };
      rStrip.innerHTML = hist.map(([dd, sc, dir]) => {
        const cls = dir === "A" ? "accum" : dir === "D" ? "dist" : "unres";
        const word = dirWord[dir] || "unknown";
        const tag = dir === "A" ? "ACCUM" : dir === "D" ? "DIST" : "UNRES";
        return `<span class="reactor-chip rdir-${cls}" role="listitem" title="Activity ${sc} on ${dd} — ${word}">${dd.slice(5)} ${icon("bolt", 12)}${sc} ${tag}</span>`;
      }).join("");
      rStrip.hidden = false;
    } else {
      /* CARD-02: this strip used to be painted into an id the shell never
         defined, so the whole block silently skipped. Now that it has a real
         host, an empty history must SAY so - hiding the row made an absent
         measurement look like a rendering fault, and blanking the cell made
         missing data indistinguishable from zero. */
      rStrip.hidden = false;
      rStrip.textContent = "no past activity sessions recorded for this name";
      rStrip.title = "Reactor history is absent for this row. It is not a measurement of zero activity.";
    }
    // G58: accumulation composite summary chip in the drawer
    if (r.accum) {
      const a = r.accum;
      const chip = document.createElement("span");
      chip.className = "reactor-chip rdir-accum";
      chip.setAttribute("role", "listitem");
      chip.title = `Abnormal activity ${a.streak} sessions in a row inside the forming base (median score ${a.medScore ?? "—"}) — possible quiet accumulation. Evidence tag, not a recommendation.`;
      chip.textContent = `ACCUM ${a.streak}D IN BASE`;
      rStrip.appendChild(chip);
      rStrip.hidden = false;
    }
  }
  document.getElementById("d-qratio").textContent = (r.qRatio !== null && r.qRatio !== undefined) ? `${r.qRatio}x` : "—";
  document.getElementById("d-adr").textContent = (r.adr20 !== null && r.adr20 !== undefined) ? `${r.adr20}%` : "—";
  /* CARD-01: adrmax had a producer and a writer but no visible host — the only
     element was inside the display:none compat block, so the value was computed,
     published, and never seen. Write it to the named visible row too, keeping the
     hidden hook in sync for any existing reader. ADR Max is a range-expansion
     THRESHOLD in percent; it is not a price level and not the deleted ADR
     envelope (audit CARD-01 explicitly forbids either). Null stays unavailable. */
  { const _amax = document.getElementById("d-adrmax");
    const _amaxVis = document.getElementById("d-adrmax-visible");
    if (_amax) _amax.textContent = (r.adrmax !== null && r.adrmax !== undefined) ? `${r.adrmax}%${r.thrustRange ? " · THRUST" : ""}` : "—";
    if (_amaxVis) {
      if (r.adrmax !== null && r.adrmax !== undefined) {
        _amaxVis.textContent = `${r.adrmax}% of price${r.thrustRange ? " · thrust range" : ""}`;
        _amaxVis.title = `ADR Max (${r.adrmax}%): the published range-expansion threshold from the THRUST_ADRMAX_V1 rule. It is a limit on daily range expansion, not a price level and not an average daily range.`;
      } else {
        /* UX-00. The producer already explains WHY adrmax is missing, in
           adrmaxNote — measured: 18/2602 rows have no adrmax and all 18 carry a
           note ("only 3 green sessions in window (need 4)"), and no row carries
           both. That note was published and never read, so these rows rendered a
           bare "unavailable" while the engine's explanation sat unused. Show the
           producer's own reason rather than inventing one, and keep unavailable
           when there is genuinely no reason to give. No arithmetic changes: this
           only surfaces text the builder already computed. */
        const _why = (typeof r.adrmaxNote === "string" && r.adrmaxNote.trim()) ? r.adrmaxNote.trim() : "";
        _amaxVis.textContent = _why ? `Not available — ${_why}` : "unavailable";
        _amaxVis.title = _why
          ? `ADR Max was not computed for this row. The reason from the producer: ${_why}. It is not a price level and not an average daily range.`
          : "ADR Max was not computed for this row. No reason was recorded by the producer.";
      }
    } }
  { const _ext10El = document.getElementById("d-ext10"); if (_ext10El) _ext10El.textContent = (typeof r.ext10Adr === "number") ? `${r.ext10Adr}x ADR` : ((typeof r.ext10Pct === "number") ? `${r.ext10Pct}%` : "—"); }
  document.getElementById("d-moveadr").textContent = (r.moveAdr !== null && r.moveAdr !== undefined) ? `${r.moveAdr.toFixed(2)}x ADR` : "—";
  
  const rsEl = document.getElementById("d-rs20");
  rsEl.textContent = r.rs20 !== null ? `${r.rs20 >= 0 ? "+" : ""}${r.rs20}pp` : "—";
  rsEl.className = `d-val num ${r.rs20 >= 0 ? "up" : "down"}`;
  document.getElementById("d-rs63pct").textContent = r.rs63Pctile !== null ? `Top ${r.rs63Pctile}%` : "—";

  // Band 5 Dossier Additions
  const tContext = getThemeContext(r);
  const accelEl = document.getElementById("d-accel-state");
  if (accelEl) {
    const accelVal = (r.accel5 !== null && r.accel5 !== undefined) ? `${r.accel5 >= 0 ? "+" : ""}${r.accel5.toFixed(2)}` : "—";
    const tok = (tContext && tContext.stateToken && tContext.stateToken !== "—") ? tContext.stateToken : ((r.accel5 !== null && r.accel5 >= 2.0) ? "ACCEL" : ((r.accel5 !== null && r.accel5 <= -2.0) ? "DETER" : "NEUTRAL"));
    accelEl.textContent = `${accelVal} → ${tok}`;
    accelEl.className = `d-val num ${ (tok === "ACCEL" || tok === "PERSIST") ? "up" : ((tok === "DETER" || tok === "FADE") ? "down" : "") }`;
  }

  const dmaEl = document.getElementById("d-dma-state");
  if (dmaEl) {
    const d20 = r.above20 ? "✓" : "✗";
    const d50 = r.above50 ? "✓" : "✗";
    const d200 = r.above200 ? "✓" : "✗";
    dmaEl.textContent = `>20d ${d20} · >50d ${d50} · >200d ${d200}`;
  }

  const rangeEl = document.getElementById("d-52w-range");
  if (rangeEl) {
    const hi = (r.distHi !== null && r.distHi !== undefined) ? `${r.distHi}%` : "—";
    const lo = (r.distLo !== null && r.distLo !== undefined) ? `+${r.distLo}%` : "—";
    rangeEl.textContent = `Hi: ${hi} · Lo: ${lo}`;
  }

  const histEl = document.getElementById("d-history");
  if (histEl) {
    const totalSess = (DATA.sessionDates && DATA.sessionDates.length) ? DATA.sessionDates.length : 253;
    histEl.textContent = `${r.hist || 0}/${totalSess} sessions`;
  }

  const listedEl = document.getElementById("d-listed-tenure");
  if (listedEl) {
    if (r.listed) {
      const lDate = new Date(r.listed + "T00:00:00");
      const sessDate = DATA.session ? new Date(DATA.session + "T00:00:00") : new Date();
      const diffYears = (sessDate - lDate) / (1000 * 60 * 60 * 24 * 365.25);
      let tenureStr = "";
      if (diffYears < 1.0) {
        const months = Math.max(1, Math.round(diffYears * 12));
        tenureStr = `${months} mo${months === 1 ? '' : 's'} · <span style="color:#38bdf8; font-weight:700;">Recent IPO ${icon("rocket", 12)}</span>`;
      } else {
        tenureStr = `${diffYears.toFixed(1)} yrs · Seasoned`;
      }
      listedEl.innerHTML = `<b>${r.listed}</b> <span style="font-size:var(--fs-micro); color:#94a3b8;">(${tenureStr})</span>`;
    } else {
      listedEl.textContent = "— (Pre-2016 Archive)";
    }
  }

  const themeEl = document.getElementById("d-theme-text");
  if (themeEl) {
    if (tContext) {
      const rkStr = tContext.rankRs63 ? `#${tContext.rankRs63}` : "—";
      const d = tContext.rankDelta5d;
      /* V1-C (2026-10-07, amateur-comprehension pass): the change read "▲2 / 5 sessions ·
         provisional" — a slash, a count and a middle dot stacked into one token. The
         same three facts now read as a clause. The tooltip on the movement span still
         carries the full provisional disclosure. */
      const dStr = (d !== null && d !== undefined) ? (d >= 0 ? `▲${d}` : `▼${Math.abs(d)}`) + " over 5 sessions (provisional)" : "— over 5 sessions (provisional)";
      const tok = tContext.stateToken || "—";
      const bVal = (tContext.breadth !== null && tContext.breadth !== undefined) ? tContext.breadth : tContext.breadthPct;
      const brdth = (bVal !== null && bVal !== undefined) ? `breadth ${bVal}%` : "";
      const cov = tContext.count ? `n=${tContext.nEligible || tContext.count}/${tContext.count}` : "";
      const stateWords = { ACCEL: "improving", FADE: "fading", DETER: "declining", PERSIST: "persistent", NEUTRAL: "flat" };
      const movement = stateWords[tok] || tok;
      themeEl.innerHTML = `<b>${htmlEscape(r.ind)} · ${htmlEscape(r.sub)}</b> — ${rkStr}, older rank change ${dStr}, <span class="theme-state-tok tok-${htmlEscape(tok)}" title="Saved movement label ${htmlEscape(tok)}; provisional, and its persistence is not checked">${htmlEscape(movement)}</span>, ${htmlEscape(brdth)}, ${htmlEscape(cov)}`;
    } else {
      themeEl.textContent = `${r.ind} · ${r.sub}`;
    }
  }

  const rankEl = document.getElementById("d-theme-rank-text");
  if (rankEl) {
    const peers = allActiveRows().filter((x) => x.sub === r.sub);
    if (peers.length > 0) {
      const sortedRs = [...peers].sort((a, b) => ((b.rs63 !== null && b.rs63 !== undefined) ? b.rs63 : -999) - ((a.rs63 !== null && a.rs63 !== undefined) ? a.rs63 : -999));
      const rkRs = sortedRs.findIndex((x) => x.s === r.s) + 1;
      const sortedVol = [...peers].sort((a, b) => ((b.rvol20 !== null && b.rvol20 !== undefined) ? b.rvol20 : -999) - ((a.rvol20 !== null && a.rvol20 !== undefined) ? a.rvol20 : -999));
      const rkVol = sortedVol.findIndex((x) => x.s === r.s) + 1;
      rankEl.textContent = `#${rkRs} of ${peers.length} by 63-session relative strength · #${rkVol} by 20-day volume ratio`;
    } else {
      rankEl.textContent = "—";
    }
  }

  const setupsEl = document.getElementById("d-setups-text");
  if (setupsEl) {
    if (r.setups && r.setups.length) {
      setupsEl.innerHTML = `<span style="color:#60a5fa; font-weight:600;">${r.setups.join(", ")}</span>`;
    } else {
      setupsEl.textContent = "none detected — no base identified, no entry levels computed";
    }
  }

  document.getElementById("d-disthi").textContent = `${r.distHi}%`;
  const _fnum = (v, suf) => (v === null || v === undefined || !isFinite(v)) ? "—" : `${v}${suf || ""}`;
  document.getElementById("d-indrs").textContent = _fnum(r.indRs20Pp, "pp");
  document.getElementById("d-eff20").textContent = _fnum(r.eff20);
  document.getElementById("d-rturn").textContent = _fnum(r.rturn20, "x");
  document.getElementById("d-tradesrel").textContent = _fnum(r.tradesRel20, "x");
  const persistEl = document.getElementById("d-persist");
  if (persistEl) {
    const subPersist = r.subIndustryRankPersist;
    persistEl.textContent = (subPersist !== null && subPersist !== undefined && Number.isFinite(Number(subPersist)))
      ? `${subPersist} verified sub-industry quartile sessions`
      : "Unavailable · older industry G20 source is unverified";
    persistEl.title = "Saved field: themePersist. G20 is the source label. This value is available only for verified, dated sub-industry groups.";
  }
  document.getElementById("d-ss").innerHTML = r.ss ? icon("star", 12) + " YES (Gap-Up Held Low)" : "No";
  document.getElementById("d-fno").innerHTML = r.fno ? icon("bolt", 12) + " YES (NSE F&O Listed)" : "Cash Market";

  const thrustEl = document.getElementById("d-thrust");
  if (thrustEl) {
    if (r.thrust) {
      thrustEl.innerHTML = `<span style="color:#c084fc; font-weight:800;">${icon("bolt", 12)}● YES (rVol ≥ 2x + Move ≥ 4%)</span>`;
    } else {
      thrustEl.textContent = "No";
      thrustEl.style.color = "#94a3b8";
    }
  }

  const zEl = document.getElementById("d-zscore");
  const zStat = document.getElementById("d-z-status");
  const zFill = document.getElementById("d-z-fill");
  if (zEl) {
    if (r.z !== undefined && r.z !== null) {
      const z = r.z;
      zEl.textContent = `${z >= 0 ? "+" : ""}${z.toFixed(2)}σ`;
      if (z >= 2.0) {
        zEl.style.color = "#00d5ff";
        if (zStat) { zStat.textContent = "EXTENDED (+2σ Overbought) — High chase risk"; zStat.style.color = "#00d5ff"; }
      } else if (z <= -2.0) {
        zEl.style.color = "#ff0062";
        if (zStat) { zStat.textContent = "OVERSOLD (-2σ Panic Dip) — Potential reversal zone"; zStat.style.color = "#ff0062"; }
      } else if (z >= -0.5 && z <= 0.8 && r.rs20 > 0) {
        zEl.style.color = "#34d399";
        if (zStat) { zStat.textContent = "COILED AT PIVOT (0σ) — Optimal low-risk entry"; zStat.style.color = "#34d399"; }
      } else {
        zEl.style.color = "#e2e8f0";
        if (zStat) { zStat.textContent = z >= 0 ? "Normal Trend Expansion" : "Digestive Pullback"; zStat.style.color = "#94a3b8"; }
      }
      if (zFill) {
        const clamped = Math.max(-3, Math.min(3, z));
        const pct = (clamped / 3) * 50;
        if (pct >= 0) {
          zFill.style.left = "50%";
          zFill.style.width = `${pct}%`;
          zFill.style.background = z >= 2.0 ? "#00d5ff" : "#38bdf8";
        } else {
          zFill.style.left = `${50 + pct}%`;
          zFill.style.width = `${Math.abs(pct)}%`;
          zFill.style.background = z <= -2.0 ? "#ff0062" : "#f87171";
        }
      }
    } else {
      zEl.textContent = "—";
      zEl.style.color = "#94a3b8";
      if (zStat) { zStat.textContent = "Insufficient history for swing pivots"; zStat.style.color = "#64748b"; }
      if (zFill) { zFill.style.width = "0%"; }
    }
  }

  // Populate Tactical Trade Plan
  const pBox = document.getElementById("tp-pivot");
  const sBox = document.getElementById("tp-stop");
  const tBox = document.getElementById("tp-target");
  const sizeHud = document.getElementById("tp-size-hud");
  // Phase 2b: ONE read of the plan, from the ONE helper. A wide base is GRADED,
  // not withheld (master §2.7 O1 / guide §2.3): the stop band says "wide stop ·
  // sized down"; only the extreme refusal cases replace the plan, with a reason.
  // R14 (2026-09-26): the drawer's pivot box is the plan-levels panel's ENTRY
  // TICK, so it is computed with the SAME entry style the rail and the card use
  // (levels.js resolveEntryStyle — the store's per-symbol override first, then
  // the regime default). Without it the drawer planned a bare pivot while the
  // rail drew the style's entry, so the two surfaces could name different
  // entries for one row.
  // item 6 (owner-gate audit 2026-09-27): drawerStyle/lvD/the gate all come from
  // the ONE reader (planFor, app.js) that TODAY's plan rows also call — a row can
  // no longer show a sized plan on TODAY while its own drawer says withheld.
  const planX = (typeof window.planFor === "function") ? window.planFor(r) : null;
  const drawerStyle = planX ? planX.style : ((typeof window.resolveEntryStyle === "function")
    ? window.resolveEntryStyle(r, (DATA && DATA.regime) ? DATA.regime.regime : null)
    : null);
  const lvD = (planX && planX.lv) ? planX.lv
    : computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, entryStyle: drawerStyle });
  // THE ONE WRITER for the drawer's plan numbers (V1_MASTER §7.4: "card and drawer
  // show plan numbers once, not twice"). Before Phase 3 the same three boxes were
  // written by two code paths (the normal plan block and again when the quality
  // gate disarmed), which is how a drawer ends up showing a level twice. Every
  // path now goes through here, once.
  const writePlanBoxes = (lv, o) => {
    const opt = o || {};
    if (!lv) {
      // §3.2: no bare em-dash — the blank names its reason.
      const reason = opt.reason || ((r.planNote && String(r.planNote)) ? String(r.planNote)
        : (r.planFamily ? `${r.planFamily} has no published levels in this payload`
          : "no plan family and no base in this payload"));
      for (const b of [pBox, sBox, tBox]) {
        if (!b) continue;
        b.textContent = `no plan — ${reason}`;
        b.title = `No trade-plan levels: ${reason}. Levels are only computed from a published plan — never guessed.`;
        b.style.color = "#94a3b8";
      }
      return;
    }
    // one sign convention: + means price must RISE to the trigger.
    // bc-precision (heartbeat 2026-09-22 17:5x): plan MONEY levels render at 2dp
    // on every surface — the card strip prints the raw level (278.65) and the
    // chart workspace prints ₹278.65/₹297.00/₹371.40, so a 1dp drawer was the
    // odd one out (278.65.toFixed(1) === "278.6", a different number on screen).
    // Checkpoint B requires pivot/stop/target to match across card, drawer and
    // workspace; only the display precision differed, never the value.
    // M5 (addendum §2, audit P1-5): distances are stated in WORDS — never a
    // signed percentage. The drawer used to print "−2.9% past"; the ONE words
    // helper (levels.js planDistanceWords) states "2.9% above trigger" instead,
    // so the drawer, the card strip and the beginner story cannot disagree.
    const distTxt = (lv.distPct === null || typeof window.planDistanceWords !== "function") ? ""
      : ` <span class="tp-dist ${Math.abs(lv.distPct) > 3 ? "far" : ""}">${window.planDistanceWords(lv)}</span>`;
    if (pBox) {
      // P3-85 (owner review 2026-09-23): the drawer is one of the surfaces that
      // must never publish a buy level at or below the close. The pivot stays
      // visible (it is the structural level every checkpoint reads), and when the
      // close has crossed it the drawer names the UN-CROSSED re-arm level from
      // the ONE reader — or states that nothing un-crossed sits above the close.
      const buyD = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lv) : null;
      const crossedTxt = (buyD && buyD.crossed)
        ? (buyD.kind === "re-arm"
          ? ` <span class="tp-dist far">trigger crossed today — re-arms above ₹${Number(buyD.level).toFixed(2)}</span>`
          : ` <span class="tp-dist far">trigger crossed today — nothing un-crossed sits above the close</span>`)
        : "";
      // R14 (2026-09-26): the entry tick is labelled as the BOUND it is. The
      // word comes from the ONE reader (levels.js planEntryBoundText) so this
      // box and the R-ladder rail can never name different entries. Geometry is
      // untouched: the level printed is still lv.pivot, the structural level.
      // When the style's own bound IS a different number (E2's ceiling sits
      // 0.5 ADR above the pivot) that number rides INSIDE the label — a bound
      // that named a price the box is not showing would be the exact confusion
      // this change exists to remove.
      const bnd = (typeof window.planEntryBound === "function") ? window.planEntryBound(lv, opt.entryStyle) : null;
      const bound = bnd ? bnd.word : (typeof window.planEntryBoundWord === "function" ? window.planEntryBoundWord(lv, opt.entryStyle) : "entry");
      const bndPx = (bnd && typeof bnd.price === "number" && Math.abs(bnd.price - lv.pivot) > 1e-9)
        ? ` ₹${window.planPriceFmt(bnd.price)}` : "";
      const boundTxt = ` <span class="tp-bound">${htmlEscape(bound + bndPx)} — bound, not a recommendation</span>`;
      pBox.innerHTML = `₹${lv.pivot.toFixed(2)}${boundTxt}${distTxt}${crossedTxt}`;
      pBox.title = (typeof window.planEntryBoundText === "function")
        ? window.planEntryBoundText(lv, opt.entryStyle)
        : bound;
      pBox.style.color = "";
    }
    const bandTxt = (lv.stopAdr === null) ? "" : ` <span class="tp-dist ${lv.stopAdr > 2 ? "far" : ""}">${lv.stopAdr.toFixed(1)} ADR ${lv.stopBand}</span>`;
    if (sBox) { sBox.innerHTML = `₹${lv.stop.toFixed(2)}${bandTxt}`; sBox.style.color = ""; }
    if (tBox) {
      // the passed-target rule (owner review 2026-09-23): a target below the entry
      // actually planned is behind price — the ratio is withheld, never a plus.
      // P3-86b: the passed state OUTRANKS the gate note — a passed level is a fact
      // about the target itself (FEDDERSHOL showed 'target waits for the gate' on a
      // row whose target was already passed).
      const tState = (typeof window.planTargetState === "function") ? window.planTargetState(lv) : { state: "live", rr: lv.rr };
      tBox.innerHTML = (tState.state === "passed")
        ? `₹${lv.target.toFixed(2)} <span class="tp-dist far">target already passed; R:R unavailable</span>`
        : opt.gated ? `— <span class="tp-dist">target waits for the gate</span>`
          : (tState.state === "none")
            ? `— <span class="tp-dist">no structural target</span>`
            : `₹${lv.target.toFixed(2)}${tState.rr !== null ? ` <span class="tp-dist">R:R ${tState.rr.toFixed(1)}</span>` : ""}`;
      tBox.style.color = "";
    }
    // G61: young-base disclosure — levels exist but the rule ran dynamically
    if (r.baseYoung) {
      const youngPill = ' <span class="young-base-pill" title="Young base: this listing has fewer than 50 sessions, so the trend-context requirement was scaled dynamically. Levels are provisional until the young-base rule is calibrated.">YOUNG</span>';
      if (pBox) pBox.innerHTML += youngPill;
      if (sBox) sBox.innerHTML += youngPill;
    }
  };
  // Reset Details collapsible
  const detEl = document.getElementById("drawer-metrics");
  if (detEl) detEl.open = false;

  // Details: Q-Score and Stop room
  const qscoreEl = document.getElementById("d-qscore");
  if (qscoreEl) qscoreEl.textContent = (r.qScore !== null && r.qScore !== undefined) ? `${r.qScore}` : "—";
  const stopRoomEl = document.getElementById("d-stop-room");
  if (stopRoomEl) stopRoomEl.textContent = (lvD && lvD.stopRoomAdr !== null && lvD.stopRoomAdr !== undefined) ? `${lvD.stopRoomAdr.toFixed(2)} ADR` : "—";

  // Desk V2 §6: WHY bullets
  const whySetupEl = document.getElementById("d-why-setup");
  if (whySetupEl) {
    const sName = (r.setups && r.setups.length) ? r.setups.map(displaySetupTag).join(", ") : displaySetupTag(r.planFamily || "Momentum");
    whySetupEl.textContent = `Setup: ${sName}`;
  }
  const whyCatEl = document.getElementById("d-why-catalyst");
  if (whyCatEl) {
    if (r.epCatalyst) {
      whyCatEl.textContent = r.epCatalyst.type === "UNVERIFIED"
        ? "Catalyst status: unverified; volume/momentum surge tag"
        : `Catalyst: ${r.epCatalyst.type || "Results"}${r.epCatalyst.period ? " " + r.epCatalyst.period : ""}${r.epCatalyst.age ? ` (${r.epCatalyst.age} sessions ago)` : ""}`;
    } else if (r.catalyst) {
      whyCatEl.textContent = `Catalyst: ${r.catalyst}`;
    } else if (r.thrust) {
      whyCatEl.textContent = `Catalyst: Volume thrust (rVol ${r.rvol20 ? r.rvol20 + 'x' : '≥2x'})`;
    } else if (r.ss) {
      whyCatEl.textContent = "Catalyst: Strong start (morning gap-up holding low)";
    } else if (r.ipo) {
      whyCatEl.textContent = "Catalyst: Recent IPO listing (< 1 year)";
    } else if (isNum(r.rs63Pctile) && r.rs63Pctile >= 80) {
      // item 7: "leadership" is only claimed once the percentile actually says top
      // decile-or-better; raw rs63/rs20 (e.g. "RS 40") is not a percentile and was
      // being read as one.
      whyCatEl.textContent = `Catalyst: Relative strength: top ${Math.max(1, 100 - Math.round(r.rs63Pctile))}% of stocks over 3 months`;
    } else {
      whyCatEl.textContent = "Catalyst: No catalyst on record";
    }
  }
  const whyStructEl = document.getElementById("d-why-structure");
  if (whyStructEl) {
    if (r.tight) {
      whyStructEl.textContent = `Structure: Volatility contraction (RMV ${r.rmv ? r.rmv.toFixed(1) : 'tight'})`;
    } else if (r.above20 && r.above50) {
      whyStructEl.textContent = "Structure: Holding above rising 20 & 50 DMA";
    } else if (r.above20) {
      whyStructEl.textContent = "Structure: Quiet consolidation above 20-day average";
    } else if (r.distHi !== null && Math.abs(r.distHi) <= 5) {
      whyStructEl.textContent = `Structure: Consolidating within ${Math.abs(r.distHi).toFixed(1)}% of 52W high`;
    } else {
      whyStructEl.textContent = "Structure: Base consolidation forming";
    }
  }

  // Desk V2 §6: PLAN (4 lines), Alerts (3 lines), Drop if (1 line)
  const planEntryVal = document.getElementById("d-plan-entry-val");
  const planStopVal = document.getElementById("d-plan-stop-val");
  const planSizeVal = document.getElementById("d-plan-size-val");
  const planExitVal = document.getElementById("d-plan-exit-val");
  const alert1 = document.getElementById("d-alert-1");
  const alert2 = document.getElementById("d-alert-2");
  const alert3 = document.getElementById("d-alert-3");
  const dropVal = document.getElementById("d-drop-val");

  const tradePlanEl = document.getElementById("tradeplan");
  if (tradePlanEl) tradePlanEl.classList.remove("plan-withheld");
  if (lvD) {
    const bound = (typeof window.planEntryBound === "function") ? window.planEntryBound(lvD, drawerStyle) : null;
    const boundWord = bound ? bound.word : "Entry";
    const validStr = r.planValidTill ? `, valid till ${r.planValidTill}` : "";
    if (planEntryVal) planEntryVal.textContent = `${boundWord} — ₹${Number(lvD.entryPrice).toFixed(2)}${validStr}`;

    const stopWhy = r.stopReason || (r.epCatalyst ? "catalyst low" : (r.tight ? "pivot low" : "structure low"));
    const stopDesc = /catalyst\s+low/i.test(String(stopWhy)) ? "catalyst-day low (lowest price that day)" : String(stopWhy);
    if (planStopVal) planStopVal.textContent = `₹${Number(lvD.stop).toFixed(2)} (${stopDesc}) · ${lvD.stopPct.toFixed(1)}%`;

    if (planSizeVal) planSizeVal.textContent = lvD.stopBand === "refuse"
      ? `${lvD.refuseReason} · ${window.planSizingInputsLine(lvD)}`
      : `${lvD.shares} shares · ${formatRupees(lvD.shares * lvD.entryPrice)} · risk ${formatRupees(lvD.riskRupees)} · ${window.planSizingInputsLine(lvD)}`;

    if (planExitVal) {
      const management = (typeof window.planManagementLine === "function") ? window.planManagementLine(lvD) : "Management rule unavailable.";
      planExitVal.textContent = management.replace(/\s*\(≥₹[^)]*\)/, "");
    }

    const oneR = (lvD.entryPrice !== null && lvD.riskPerShare !== null) ? (lvD.entryPrice + lvD.riskPerShare) : (lvD.target || null);
    if (alert1) alert1.textContent = `1. Trigger: ₹${lvD.pivot.toFixed(2)}`;
    if (alert2) alert2.textContent = `2. Stop loss: ₹${lvD.stop.toFixed(2)}`;
    if (alert3) alert3.textContent = `3. 1R Target: ${oneR !== null ? '₹' + oneR.toFixed(2) : '—'}`;

    if (dropVal) dropVal.innerHTML = `<b>Drop if:</b> price closes below stop (₹${lvD.stop.toFixed(2)}) before triggering`;

    const noteW0 = document.getElementById("plan-withheld-note");
    if (noteW0) noteW0.style.display = "none";
    writePlanBoxes(lvD);

    // G9 / Phase 2b: management read from the plan's family (§2.3) — breakeven at
    // +1R, then the 10 EMA (continuation families) or the higher lows (reversal
    // families). No ADR arithmetic, and the dead ADR-band wording is gone.
    const mgmtNote = document.getElementById("tp-mgmt-note");
    if (mgmtNote) {
      mgmtNote.textContent = window.planManagementLine(lvD);
      mgmtNote.style.display = "block";
    }
    // U1: this tool's own record for this setup family
    const famNote = document.getElementById("tp-family-note");
    if (famNote) {
      const fam = (r.setups && r.setups.length) ? r.setups[0] : null;
      const fAgg = (fam && DATA.outcomes && DATA.outcomes.families) ? DATA.outcomes.families[fam] : null;
      if (fAgg && fAgg.n >= 10) {
        famNote.textContent = `Reference only · not a validated edge. Historical ${displaySetupTag(fam)} tag outcomes (all occurrences, not just the filtered shortlist): ${fAgg.winPct}% win · ${fAgg.stopped} stopped · ${fAgg.flat} flat · n=${fAgg.n} (entry-at-trigger, 5-session stop)`;
        famNote.style.display = "block";
      } else if (fam) {
        famNote.textContent = `Reference only · not a validated edge. Historical ${displaySetupTag(fam)} tag outcomes (all occurrences, not just the filtered shortlist): insufficient graded history (n=${fAgg ? fAgg.n : 0}).`;
        famNote.style.display = "block";
      } else {
        famNote.style.display = "none";
      }
    }
    // Band 3 & 5 position sizing in drawer (W15-D7 / Phase 2b: the helper's own
    // numbers + the honest band verdict — the ✓ only when the stop passed).
    const bandCopy = window.planStopBandCopy(lvD);
    if (sizeHud) {
      sizeHud.innerHTML = (lvD.stopBand === "refuse")
        ? `<span>NO SIZE TAKEN — ${htmlEscape(window.planRefusalReason(lvD))} · ${htmlEscape(window.planSizingInputsLine(lvD))}</span> <span class="cap-pill" title="plan refused by the stop bands">refused</span>`
        : `<span>POSITION AT ${STATE.riskPct}% OF ${formatRupees(STATE.capital)}: <b>${lvD.shares} shares</b> · <b>${formatRupees(lvD.shares * lvD.entryPrice)}</b> · risk <b>${formatRupees(lvD.riskRupees)}</b> · binding: ${lvD.binding} · ${htmlEscape(window.planSizingInputsLine(lvD))}</span>` +
          ` <span class="${bandCopy.tone === "ok" ? "risk-bound-pill" : "cap-pill"}" title="stop band: ${lvD.stopBand}${lvD.stopAdr !== null ? ` · ${lvD.stopAdr.toFixed(2)} ADR` : ""}${lvD.entryState !== "at" ? ` · entry state: ${lvD.entryState}` : ""}">${bandCopy.text}</span>`;
      sizeHud.style.display = "flex";
    }
  } else {
    if (planEntryVal) planEntryVal.textContent = "— (no published plan)";
    if (planStopVal) planStopVal.textContent = "—";
    if (planSizeVal) planSizeVal.textContent = "Sizing unavailable · no published plan";
    if (planExitVal) planExitVal.textContent = "—";
    if (alert1) alert1.textContent = "1. Trigger: —";
    if (alert2) alert2.textContent = "2. Stop loss: —";
    if (alert3) alert3.textContent = "3. 1R Target: —";
    if (dropVal) dropVal.innerHTML = "<b>Drop if:</b> no active trade plan";

    // W15-F5: missing levels are neutral grey, not the risk/semantic colour.
    // Phase 2b: the reason comes from the plan's own note first (the builder
    // explains its refusals), then the base geometry, then the listing age.
    // §3.2: the blank is NAMED ("no plan — <reason>"), never a bare em-dash.
    let reason = (r.planNote && String(r.planNote)) ? String(r.planNote)
      : (r.planFamily ? `${r.planFamily} has no published levels in this payload`
        : "no plan family and no base in this payload");
    if (!r.planFamily && (r.hist || 0) < 50) {
      reason = `listed ${r.hist} sessions — too young for base detection (needs 50+)`;
    } else if (!r.planFamily && (r.stagePrior === "running" || r.stagePrior === "breaking")) {
      reason = "no current base — prior breakout still running";
    }
    writePlanBoxes(null, { reason });
    const mgmtW2 = document.getElementById("tp-mgmt-note");
    if (mgmtW2) mgmtW2.style.display = "none";
    if (sizeHud) sizeHud.style.display = "none";
  }
  paintPriceRuler(lvD, null, !!(planX && planX.withheld));
  try { paintClRangeBar(r); } catch (e) {}
  try { paintAtrExtGauge(r); } catch (e) {}

  // Wire prev / next / copy levels buttons
  const btnPrev = document.getElementById("btn-prev-sym");
  const btnNext = document.getElementById("btn-next-sym");
    // Tradeability Hazards in Drawer
  const dHazards = document.getElementById("d-hazards-wrap");
  if (dHazards) {
    if (r.hazards && r.hazards.length) {
      let hHtml = "";
      if (r.hazards.includes("T2T")) {
        hHtml += `<div class="hazard-alert t2t">&#128680; <b>TRADE-TO-TRADE (BE SERIES)</b>: 100% compulsory gross delivery. Intraday squaring-off prohibited. Cannot exit intraday.</div>`;
      }
      if (r.hazards.includes("CIRCUIT_2PCT")) {
        hHtml += `<div class="hazard-alert circuit">&#9888; <b>INFERRED 2% BAND TAG · NOT VERIFIED EXCHANGE METADATA</b>: This proxy is not proof of a statutory price limit or an active lock. The current screening rule still treats the tag as a refusal; source calibration remains open.</div>`;
      }
      if (r.hazards.includes("CIRCUIT_5PCT")) {
        hHtml += `<div class="hazard-alert circuit">&#9888; <b>REPORTED 5% PRICE-BAND TAG · LOCK UNVERIFIED</b>: This payload label does not establish the current official band or an active locked state.</div>`;
      }
      if (r.hazards.includes("CIRCUIT_LADDER")) {
        hHtml += `<div class="hazard-alert circuit">&#128680; <b>CIRCUIT LADDER — EXIT-ONLY</b>: consecutive locked sessions on shrinking volume. Entering here means buying a book with no sellers left; exits close just as fast.</div>`;
      }
      if (r.hazards.includes("LOW_LIQUIDITY") || r.hazards.includes("ILLIQUID")) {
        hHtml += `<div class="hazard-alert liquidity">&#9888;&#65039; <b>LOW LIQUIDITY (${r.adtvCr !== null && r.adtvCr !== undefined ? r.adtvCr.toFixed(1) + " Cr 20-day ADTV" : "no 20-day ADTV yet — young listing"})</b>: High impact cost and exit liquidity risk.</div>`;
      }
      const displayedHazards = new Set(["T2T", "CIRCUIT_2PCT", "CIRCUIT_5PCT", "CIRCUIT_LADDER", "LOW_LIQUIDITY", "ILLIQUID"]);
      for (const flag of r.hazards) {
        if (displayedHazards.has(flag)) continue;
        const label = htmlEscape(String(flag).replace(/_/g, " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase()));
        hHtml += `<div class="hazard-alert other"><b>${label}</b>: Risk flag recorded in this payload; no further interpretation is asserted.</div>`;
      }
      dHazards.innerHTML = hHtml;
      dHazards.style.display = "block";
    } else {
      dHazards.innerHTML = "";
      dHazards.style.display = "none";
    }
  }

  // Tiered Quality & Anti-Rigging Gate in Drawer
  const gateEl = document.getElementById("d-tiered-gate");
  if (gateEl) {
    const gateRes = (planX && planX.gate) ? planX.gate : evaluateStockGates(r);
    if (!gateRes.enabled) {
      gateEl.innerHTML = '<span style="color:#94a3b8;">Gates Disabled (All Pass)</span>';
    } else if (gateRes.passed) {
      gateEl.innerHTML = `<span style="color:#10b981; font-weight:700;">${icon("check", 12)} Clean Setup Pass</span> <span style="font-size:var(--fs-micro); color:#94a3b8;">(${gateRes.tier} Tier)</span>`;
    } else {
      // item 6: the plain-english reason (planGateReasonPlain / planX.withheldReason)
      // is what TODAY's plan row prints too — same words on both surfaces.
      const plainReason = (planX && planX.withheldReason) ? planX.withheldReason
        : ((typeof window.planGateReasonPlain === "function") ? window.planGateReasonPlain(gateRes.reason) : gateRes.reason);
      gateEl.innerHTML = `<span class="drawer-gate-disarmed">${icon("warning", 12)} Disarmed: ${gateRes.reason}</span>`;
      // W15-C2: a disarmed candidate loses its plan visibly — reason replaces levels.
      // 2026-09-19 (owner): the levels stay visible even when the plan is gated — they
      // are measured geometry from the published plan, not advice. Only the target and
      // sizing are withheld. Phase 2b: the levels shown are the PLAN's own (lvD), so
      // this panel can never print a different pivot than the card above it.
      const tpEl = document.getElementById("tradeplan");
      if (tpEl) tpEl.classList.add("plan-withheld");
      const noteEl = document.getElementById("plan-withheld-note");
      if (noteEl) { noteEl.textContent = `Plan withheld — ${plainReason}. The plan levels below are fact; entry, target and sizing wait until the gate passes.`; noteEl.style.display = "block"; }
      // The plan numbers are written by the ONE writer (writePlanBoxes) — the
      // gated branch re-uses it with the target held back, instead of printing
      // the pivot and stop a second time from a hand-rolled copy.
      writePlanBoxes(lvD, { gated: true, reason: (lvD ? null : "no plan in this payload — nothing to gate") });
      if (planEntryVal) planEntryVal.textContent = `withheld — ${plainReason}`;
      if (planSizeVal) planSizeVal.textContent = "Sizing withheld — entry gate not passed";
      if (planExitVal) planExitVal.textContent = "Management withheld — entry gate has not passed.";
      if (alert3) alert3.textContent = "3. 1R Target: waits for gate";
      const famNoteW = document.getElementById("tp-family-note");
      if (famNoteW) famNoteW.style.display = "none";
      const mgmtW3 = document.getElementById("tp-mgmt-note");
      if (mgmtW3) mgmtW3.style.display = "none";
      if (sizeHud) sizeHud.style.display = "none";
    }
  }

  mountDrawerPlanGraphics(lvD, r, {
    gated: !!(planX && planX.withheld),
    entryCopy: planX && planX.gate && planX.gate.enabled && !planX.gate.passed
      ? planGateReasonPlain(planX.gate.reason)
      : (planEntryVal ? planEntryVal.textContent : ""),
    sizeCopy: planSizeVal ? planSizeVal.textContent : ""
  });
  presentSignalPlanTickets(lvD, r, drawerStyle);

  const btnCopy = document.getElementById("btn-copy-levels");

  function getShortlistSymbols() {
    // P1-11: the list item is the one-line row (.cand-row); an expanded card
    // (.sc-expanded .radar-card) is the same symbol, so the rows are the list.
    const cards = Array.from(document.querySelectorAll("#radarwrap .cand-row[data-sym], #today .today-p-row[data-symbol]"));
    return cards.map((c) => c.getAttribute("data-sym") || c.getAttribute("data-symbol")).filter(Boolean);
  }

  if (btnPrev) {
    btnPrev.onclick = () => {
      const list = getShortlistSymbols();
      if (!list.length) return;
      const idx = list.indexOf(STATE.selectedSymbol);
      const prevSym = idx > 0 ? list[idx - 1] : list[list.length - 1];
      openDrawer(prevSym);
    };
  }
  if (btnNext) {
    btnNext.onclick = () => {
      const list = getShortlistSymbols();
      if (!list.length) return;
      const idx = list.indexOf(STATE.selectedSymbol);
      const nextSym = idx >= 0 && idx < list.length - 1 ? list[idx + 1] : list[0];
      openDrawer(nextSym);
    };
  }
  if (btnCopy) {
    btnCopy.onclick = () => {
      const oneR = lvD ? (lvD.entryPrice + lvD.riskPerShare) : null;
      const text = lvD
        ? `${r.s} Alerts: Trigger ₹${lvD.pivot.toFixed(2)} | Stop ₹${lvD.stop.toFixed(2)} | 1R Target ₹${oneR !== null ? oneR.toFixed(2) : '—'}`
        : `${r.s} (no published plan)`;
      if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(() => {
          btnCopy.textContent = "✓ copied!";
          setTimeout(() => { btnCopy.innerHTML = (typeof icon === "function" ? icon("clipboard", 12) : "") + " Copy alerts"; }, 1500);
        });
      }
    };
  }

  // Desk V2 §6: Drawer action buttons (Log trade · Watch · Skip)
  const btnLog = document.getElementById("btn-drawer-log");
  if (btnLog) {
    btnLog.onclick = () => {
      if (window.SATMAPS_JOURNAL) {
        const ent = lvD ? lvD.entryPrice : r.px;
        const stp = lvD ? lvD.stop : null;
        const shs = lvD ? lvD.shares : null;
        const res = window.SATMAPS_JOURNAL.logPosition(r.s, ent, stp, shs, "Logged from drawer");
        if (res.ok) {
          btnLog.textContent = "✓ Logged!";
          setTimeout(() => { btnLog.textContent = "Log trade"; }, 2000);
          const t = document.getElementById("today");
          if (t && typeof window.renderToday === "function") window.renderToday(t);
        } else {
          btnLog.textContent = res.why || "Already logged";
          setTimeout(() => { btnLog.textContent = "Log trade"; }, 2000);
        }
      }
    };
  }

  const btnWatch = document.getElementById("btn-drawer-watch");
  if (btnWatch) {
    const updateWatchBtn = () => {
      const inWatch = STATE.watchlist && STATE.watchlist.includes(r.s);
      btnWatch.textContent = inWatch ? "Watching ✓" : "Watch";
      btnWatch.classList.toggle("active", !!inWatch);
    };
    updateWatchBtn();
    btnWatch.onclick = () => {
      if (!STATE.watchlist) STATE.watchlist = [];
      const idx = STATE.watchlist.indexOf(r.s);
      if (idx >= 0) STATE.watchlist.splice(idx, 1);
      else STATE.watchlist.push(r.s);
      try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch(e) {}
      updateWatchBtn();
    };
  }

  const btnSkip = document.getElementById("btn-drawer-skip");
  if (btnSkip) {
    btnSkip.onclick = () => {
      const list = getShortlistSymbols();
      if (!list.length) { closeDrawer(); return; }
      const idx = list.indexOf(STATE.selectedSymbol);
      if (idx >= 0 && idx < list.length - 1) {
        openDrawer(list[idx + 1]);
      } else {
        closeDrawer();
      }
    };
  }

  drawLuxChart(r);
  d.classList.add("open");
  // A.1: the drawer's instrument lines — distances, ADR bands, the sizing pill,
  // the intel lines and the hazard alerts — are stamped from the one registry.
  applyExplain(d);
  // S-63: the observation facet (under PLAN) renders from the EXISTING observation
  // store (window.LIVE_SHORTLIST). Optional by construction: a missing module or a
  // missing store leaves the calm disabled state, never a broken drawer.
  try {
    if (window.SatMapsObsFacet && typeof window.SatMapsObsFacet.render === "function") {
      window.SatMapsObsFacet.render(r, lvD);
    }
  } catch (_) { /* the observation facet is never fatal */ }
  // S-67: the inline Explain disclosure (WHY section) resets to idle for the symbol
  // just opened. Optional by construction: a missing module leaves the drawer as it
  // was; the panel never opens on its own.
  try {
    if (window.SATMapsAssistant && typeof window.SATMapsAssistant.render === "function") {
      window.SATMapsAssistant.render(r, lvD);
    }
  } catch (_) { /* the explain disclosure is never fatal */ }
  // S-70 (owner audit V70-06): the Analyst drawer row reads
  // STATE.selectedSymbol, but it was only ever mounted at boot(). Opening a
  // different stock therefore left the PREVIOUS symbol's row in place, and
  // every name that actually has a proposal read "no proposal for this name in
  // this briefing". Re-render it here — openDrawer is the single place the
  // selected symbol changes.
  try {
    if (window.SatMapsAnalyst && typeof window.SatMapsAnalyst.mountDrawerRow === "function") {
      window.SatMapsAnalyst.mountDrawerRow();
    }
  } catch (_) { /* the Assistant row is never fatal */ }
}

function closeDrawer() {
  const drawer = document.getElementById("drawer");
  const h = DRAWER_MORPH;
  DRAWER_MORPH = null;
  if (h && !h.instant) {
    // §7.1 step 5: the reverse into the SAME stored origin rect; the drawer then
    // leaves instantly (mp-no-slide) so nothing flashes at the handoff.
    drawer.classList.add("mp-no-slide");
    h.close(() => {
      drawer.classList.remove("open");
      drawer.style.opacity = "";
      const restore = () => drawer.classList.remove("mp-no-slide");
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(() => requestAnimationFrame(restore));
      else restore();
      if (__drawerLastFocus && __drawerLastFocus.focus) __drawerLastFocus.focus();
    });
    return;
  }
  drawer.classList.remove("open");
  if (__drawerLastFocus && __drawerLastFocus.focus) __drawerLastFocus.focus(); // W15-E7
}
document.getElementById("drawerclose").addEventListener("click", closeDrawer);
window.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  const sd = document.getElementById("drawer");
  if (sd && sd.classList.contains("open")) { closeDrawer(); return; }
  const td = document.getElementById("theme-drawer");
  if (td && !td.hidden && td.classList.contains("open") && typeof closeThemeDrawer === "function") {
    closeThemeDrawer();
  }
});

﻿/* ── §5.17 / §6.2 Theme analytics drawer (visual-only, existing fields) ── */
let THEME_DRAWER_NAME = null;
let THEME_DRAWER_GRAIN = "sub_industry";
let THEME_DRAWER_BACK = null;
let THEME_DRAWER_BACK_GRAIN = "sub_industry";

function themeDrawerReducedMotion() {
  try {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (_) { return false; }
}

function themeArrayForGrain(grain) {
  if (!DATA) return [];
  if (grain === "industry") return Array.isArray(DATA.industryThemes) ? DATA.industryThemes : [];
  if (grain === "sector") return Array.isArray(DATA.sectorThemes) ? DATA.sectorThemes : [];
  return Array.isArray(DATA.themes) ? DATA.themes : [];
}

function themeMembersFor(themeName, grain = "sub_industry") {
  const rows = (typeof allActiveRows === "function") ? allActiveRows() : ((DATA && DATA.rows) || []);
  const field = grain === "industry" ? "ind" : grain === "sector" ? "sector" : "sub";
  return rows.filter((r) => r && r[field] === themeName);
}

function toggleSetupExplanation() {
  const button = document.getElementById("d-setup-explain-toggle");
  const panel = document.getElementById("d-setup-explanation");
  if (!button || !panel) return;
  const expanded = button.getAttribute("aria-expanded") === "true";
  button.setAttribute("aria-expanded", expanded ? "false" : "true");
  panel.hidden = expanded;
}

function paintSetupExplanation(row) {
  const api = window.SATMapsSetupExplanations;
  const model = api && typeof api.buildSetupExplanation === "function"
    ? api.buildSetupExplanation(row, DATA && DATA.session)
    : null;
  const button = document.getElementById("d-setup-explain-toggle");
  const panel = document.getElementById("d-setup-explanation");
  const observed = document.getElementById("d-setup-explain-observed");
  const status = document.getElementById("d-setup-explain-status");
  const reason = document.getElementById("d-setup-explain-status-reason");
  const concepts = document.getElementById("d-setup-explain-concepts");
  if (!model || !panel || !observed || !status || !reason || !concepts) return;
  if (button) button.setAttribute("aria-expanded", "false");
  panel.hidden = true;
  observed.textContent = model.observed;
  status.textContent = model.status;
  reason.textContent = model.statusReason;
  concepts.replaceChildren();

  model.items.forEach((item) => {
    const article = document.createElement("article");
    article.className = "setup-explain-concept";
    const heading = document.createElement("h4");
    heading.textContent = item.title;
    const interpretation = document.createElement("p");
    interpretation.textContent = "Interpretation: " + item.interpretation;
    const diagram = document.createElement("div");
    diagram.className = "setup-explain-diagram";
    diagram.setAttribute("role", "img");
    diagram.setAttribute("aria-label", "Illustrative concept diagram only; not this stock's candles, prices, or dates.");
    const caption = document.createElement("p");
    caption.className = "setup-explain-diagram-label";
    caption.textContent = "Illustrative concept only — not this stock’s candles, prices, or dates.";
    const steps = document.createElement("ol");
    steps.className = "setup-explain-steps";
    item.illustration.forEach((step) => {
      const li = document.createElement("li");
      li.textContent = step;
      steps.appendChild(li);
    });
    diagram.append(caption, steps);
    article.append(heading, interpretation, diagram);
    concepts.appendChild(article);
  });

  if (!model.items.length) {
    const note = document.createElement("p");
    note.className = "setup-explain-unsupported";
    note.textContent = "No supported concept is registered for this setup label. No detector meaning is inferred.";
    concepts.appendChild(note);
  }

  // S-51: five source stages, the attributed entry choices, the timeframe
  // checklist (intraday = Data needed), invalidation/gaps/slippage and the
  // kept-separate source conflicts. This painter only displays registry copy;
  // it never writes to a plan, level, size, order or signal field.
  const stagesHost = document.getElementById("d-setup-explain-stages");
  if (stagesHost) {
    stagesHost.replaceChildren();
    (model.stages || []).forEach((stage, index) => {
      const li = document.createElement("li");
      const heading = document.createElement("h6");
      heading.textContent = (index + 1) + ". " + stage.title;
      const definition = document.createElement("p");
      definition.textContent = stage.definition;
      const checks = document.createElement("p");
      checks.textContent = "Check: " + stage.checks;
      const source = document.createElement("p");
      source.className = "setup-explain-src";
      source.textContent = "Source: " + stage.source;
      li.append(heading, definition, checks, source);
      if (stage.notes && stage.notes.length) {
        const notes = document.createElement("ul");
        notes.className = "setup-explain-notes";
        stage.notes.forEach((note) => {
          const item = document.createElement("li");
          item.textContent = note.text + " ";
          const attribution = document.createElement("span");
          attribution.className = "setup-explain-src";
          attribution.textContent = "(" + note.source + ")";
          item.appendChild(attribution);
          notes.appendChild(item);
        });
        li.appendChild(notes);
      }
      stagesHost.appendChild(li);
    });
  }

  const alternativesHost = document.getElementById("d-setup-explain-alternatives");
  if (alternativesHost) {
    alternativesHost.replaceChildren();
    (model.alternatives || []).forEach((alt) => {
      const li = document.createElement("li");
      const heading = document.createElement("h6");
      heading.textContent = alt.title;
      const detail = document.createElement("p");
      detail.textContent = alt.detail;
      const standing = document.createElement("p");
      standing.className = "setup-explain-standing";
      standing.textContent = alt.standing;
      const source = document.createElement("p");
      source.className = "setup-explain-src";
      source.textContent = "Source: " + alt.source;
      li.append(heading, detail, standing, source);
      alternativesHost.appendChild(li);
    });
  }

  const timeframesHost = document.getElementById("d-setup-explain-timeframes");
  if (timeframesHost && model.timeframes) {
    timeframesHost.replaceChildren();
    (model.timeframes.rows || []).forEach((row) => {
      const wrap = document.createElement("div");
      wrap.className = "setup-explain-tf";
      const line = document.createElement("p");
      line.className = "setup-explain-tf-row";
      const name = document.createElement("b");
      name.textContent = row.title + ": ";
      const standing = document.createElement("span");
      standing.className = "setup-explain-tf-standing";
      standing.textContent = row.standing;
      line.append(name, standing);
      const detail = document.createElement("p");
      detail.className = "setup-explain-tf-detail";
      detail.textContent = row.detail;
      wrap.append(line, detail);
      timeframesHost.appendChild(wrap);
    });
    const refusal = document.createElement("p");
    refusal.className = "setup-explain-refusal";
    refusal.textContent = model.timeframes.reason || "";
    timeframesHost.appendChild(refusal);
    const timeNotes = document.createElement("ul");
    timeNotes.className = "setup-explain-notes";
    (model.timeframes.notes || []).forEach((text) => {
      const item = document.createElement("li");
      item.textContent = text;
      timeNotes.appendChild(item);
    });
    timeframesHost.appendChild(timeNotes);
  }

  const invalidationHost = document.getElementById("d-setup-explain-invalidation");
  if (invalidationHost) {
    invalidationHost.replaceChildren();
    (model.invalidation || []).forEach((bullet) => {
      const li = document.createElement("li");
      li.textContent = bullet.text + " ";
      const attribution = document.createElement("span");
      attribution.className = "setup-explain-src";
      attribution.textContent = "(" + bullet.source + ")";
      li.appendChild(attribution);
      invalidationHost.appendChild(li);
    });
  }

  const conflictsHost = document.getElementById("d-setup-explain-conflicts");
  if (conflictsHost) {
    conflictsHost.replaceChildren();
    (model.conflicts || []).forEach((conflict) => {
      const li = document.createElement("li");
      const heading = document.createElement("b");
      heading.textContent = conflict.title + ": ";
      const text = document.createElement("span");
      text.textContent = conflict.text + " ";
      const attribution = document.createElement("span");
      attribution.className = "setup-explain-src";
      attribution.textContent = "(" + conflict.source + ")";
      li.append(heading, text, attribution);
      conflictsHost.appendChild(li);
    });
  }

  // S-52: management and setup-specific exits. The registry copy only - open
  // questions with their attributed source answers, the row's own structural
  // risk / liquidity / circuit / event measures, the eight-week HOLD kept
  // separate from S-43's undefined eight-week PIVOT, and the source examples.
  // This painter writes no plan, level, size, order, stop or signal field.
  const mgmt = model.management;
  const mgmtStatus = document.getElementById("d-mgmt-status");
  const mgmtReason = document.getElementById("d-mgmt-status-reason");
  if (mgmt && mgmtStatus && mgmtReason) {
    mgmtStatus.textContent = mgmt.status;
    mgmtReason.textContent = mgmt.statusReason;
  }
  const mgmtHost = document.getElementById("d-setup-explain-mgmt");
  if (mgmtHost && mgmt) {
    mgmtHost.replaceChildren();
    (mgmt.items || []).forEach((item, index) => {
      const li = document.createElement("li");
      const group = document.createElement("p");
      group.className = "setup-explain-group";
      group.textContent = item.group + " \u00b7 " + item.title;
      const detail = document.createElement("p");
      detail.textContent = item.detail;
      const answer = document.createElement("p");
      answer.className = "setup-explain-answer";
      answer.textContent = "Answer: " + item.answer + " \u2014 " + item.standing;
      const source = document.createElement("p");
      source.className = "setup-explain-src";
      source.textContent = "Source: " + item.source;
      li.append(group, detail, answer, source);
      mgmtHost.appendChild(li);
    });
    const refusal = document.createElement("p");
    refusal.className = "setup-explain-refusal";
    refusal.textContent = mgmt.refusal || "";
    mgmtHost.appendChild(refusal);
  }
  const riskHost = document.getElementById("d-setup-explain-risk");
  if (riskHost && mgmt && mgmt.risk) {
    riskHost.replaceChildren();
    const table = document.createElement("div");
    table.className = "setup-explain-risk-grid";
    (mgmt.risk.lines || []).forEach((line) => {
      const cell = document.createElement("div");
      cell.className = "setup-explain-risk-cell";
      const label = document.createElement("span");
      label.className = "setup-explain-risk-label";
      label.textContent = line.label;
      const value = document.createElement("b");
      value.className = "setup-explain-risk-value";
      value.textContent = line.value;
      cell.append(label, value);
      table.appendChild(cell);
    });
    riskHost.appendChild(table);
    const note = document.createElement("p");
    note.className = "setup-explain-notes";
    note.textContent = mgmt.risk.note || "";
    riskHost.appendChild(note);
  }
  const holdHost = document.getElementById("d-setup-explain-holdpivot");
  if (holdHost && mgmt && mgmt.holdVersusPivot) {
    holdHost.replaceChildren();
    const hold = document.createElement("p");
    hold.textContent = mgmt.holdVersusPivot.hold;
    const pivot = document.createElement("p");
    pivot.textContent = mgmt.holdVersusPivot.pivot;
    const source = document.createElement("p");
    source.className = "setup-explain-src";
    source.textContent = "Source: " + mgmt.holdVersusPivot.source;
    holdHost.append(hold, pivot, source);
  }
  const examplesHost = document.getElementById("d-setup-explain-examples");
  if (examplesHost && mgmt) {
    examplesHost.replaceChildren();
    (mgmt.examples || []).forEach((example) => {
      const li = document.createElement("li");
      li.textContent = example.text + " ";
      const attribution = document.createElement("span");
      attribution.className = "setup-explain-src";
      attribution.textContent = "(" + example.source + ")";
      li.appendChild(attribution);
      examplesHost.appendChild(li);
    });
  }
}

function paintThemeAnalytics(members, themeName, grain) {
  const analytics = window.SatMapsThemeAnalytics;
  const host = document.createElement("div");
  host.className = "td-theme-analytics";
  if (!analytics || !DATA || !DATA.themePositionMap) {
    host.textContent = "Position map and member comparison are unavailable in this payload.";
    return host;
  }
  const field = grain === "industry" ? "ind" : grain === "sector" ? "sector" : "sub";
  // The builder's theme groups use mapped, non-ETF equity rows. Keep this new
  // cohort independent of card filters and the optional ETF display toggle.
  const cohortRows = analytics.selectMappedEquityCohort(DATA.rows, field, themeName);
  const snapshot = analytics.buildGroupSnapshot(cohortRows, DATA.themePositionMap);
  const benchmark = DATA.returnBenchmarks || null;
  const description = document.createElement("p");
  description.className = "td-theme-analytics-note";
  const positionSource = DATA.themePositionMap;
  /* Repair of DEC-103 collateral: my earlier rewrite APPENDED band thresholds to this
     caption while the original sentence that already stated them survived below it, so
     the bands were printed twice - redundant on screen and 43 words of primary prose.
     Kept once, in plain words, with the session and source still stated. The full
     caveat set stays available in the <details> measurement block just below. */
  description.textContent = "Each dot is one stock. Its position shows how far its price sits "
    + "from its recent average. Bands are measured in daily average-range units. "
    + (positionSource.session || "—") + " · source " + (positionSource.source || "not stated") + ".";
  host.appendChild(description);

  const measurement = document.createElement("details");
  measurement.className = "td-theme-analytics-measurement";
  const measurementSummary = document.createElement("summary");
  measurementSummary.textContent = "How this is measured";
  const measurementText = document.createElement("p");
  measurementText.textContent = "Daily distance = (close − 21-session average) / 14-session average true range. "
    + "Weekly distance = (last completed week close − 10-week average) / weekly average true range.";
  measurement.append(measurementSummary, measurementText);
  host.appendChild(measurement);

  const controls = document.createElement("div");
  controls.className = "td-theme-analytics-controls";
  const label = document.createElement("label");
  label.textContent = "Position state";
  const select = document.createElement("select");
  select.setAttribute("aria-label", "Filter selected group by position state");
  const all = document.createElement("option");
  all.value = "all";
  all.textContent = "All members";
  select.appendChild(all);
  Object.keys(snapshot.counts.byState).sort().forEach((state) => {
    const option = document.createElement("option");
    option.value = state;
    option.textContent = state.replace(/_/g, " ");
    select.appendChild(option);
  });
  if (snapshot.counts.unavailable) {
    const option = document.createElement("option");
    option.value = "unavailable";
    option.textContent = "Unavailable — one or both measures missing";
    select.appendChild(option);
  }
  label.appendChild(select);
  controls.appendChild(label);
  host.appendChild(controls);

  const content = document.createElement("div");
  content.className = "td-theme-analytics-content";
  host.appendChild(content);
  let sortKey = "symbol", sortDirection = "asc";

  function makePositionMap(visible) {
    const points = visible.mapMembers;
    const wrap = document.createElement("div");
    wrap.className = "td-position-map-wrap";
    const head = document.createElement("div");
    head.className = "td-position-map-count";
    const stateCount = Object.entries(snapshot.counts.byState).map(([state, count]) => state.replace(/_/g, " ") + ": " + count).join(" · ");
    head.textContent = "Cohort " + snapshot.total + " · evaluated " + snapshot.counts.evaluated + " · unavailable " + snapshot.counts.unavailable + " (daily " + snapshot.counts.dailyUnavailable + "; weekly " + snapshot.counts.weeklyUnavailable + ")" + (stateCount ? " · " + stateCount : "");
    wrap.appendChild(head);
    const showing = document.createElement("div");
    showing.className = "td-position-map-count muted";
    showing.textContent = "Showing " + visible.shown + " of " + visible.total + " members · removed by filter " + visible.removedByFilter + " · plotted " + points.length;
    wrap.appendChild(showing);
    if (!points.length) {
      const empty = document.createElement("p");
      empty.className = "muted";
      empty.textContent = "No evaluated members match this state filter.";
      wrap.appendChild(empty);
      return wrap;
    }
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", "0 0 620 350");
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", "Daily distance from EMA21 in ATR units by weekly distance from SMA10 in ATR units. Each point is a group member; select a point to open its record.");
    const left = 54, right = 600, top = 14, bottom = 300;
    const xs = points.map((point) => point.daily), ys = points.map((point) => point.weekly);
    const extent = (values) => {
      let min = Math.min(...values), max = Math.max(...values);
      if (min === max) { min -= 0.5; max += 0.5; }
      const pad = (max - min) * 0.06;
      return [min - pad, max + pad];
    };
    const [xMin, xMax] = extent(xs), [yMin, yMax] = extent(ys);
    const x = (value) => left + ((value - xMin) / (xMax - xMin)) * (right - left);
    const y = (value) => bottom - ((value - yMin) / (yMax - yMin)) * (bottom - top);
    const axis = document.createElementNS(svgNS, "path");
    axis.setAttribute("d", "M" + left + " " + top + "V" + bottom + "H" + right);
    axis.setAttribute("fill", "none"); axis.setAttribute("class", "td-position-axis"); svg.appendChild(axis);
    [[left, bottom + 18, xMin], [right, bottom + 18, xMax]].forEach(([cx, cy, value]) => {
      const text = document.createElementNS(svgNS, "text");
      text.setAttribute("x", cx); text.setAttribute("y", cy); text.setAttribute("text-anchor", cx === left ? "start" : "end");
      text.setAttribute("class", "td-position-tick"); text.textContent = Number(value).toFixed(1); svg.appendChild(text);
    });
    [[left - 8, bottom, yMin], [left - 8, top + 4, yMax]].forEach(([cx, cy, value]) => {
      const text = document.createElementNS(svgNS, "text");
      text.setAttribute("x", cx); text.setAttribute("y", cy); text.setAttribute("text-anchor", "end");
      text.setAttribute("class", "td-position-tick"); text.textContent = Number(value).toFixed(1); svg.appendChild(text);
    });
    const xLabel = document.createElementNS(svgNS, "text");
    xLabel.setAttribute("x", (left + right) / 2); xLabel.setAttribute("y", 344); xLabel.setAttribute("text-anchor", "middle");
    xLabel.setAttribute("class", "td-position-axis-label"); xLabel.textContent = "Daily distance from EMA21 (ATR14 units)"; svg.appendChild(xLabel);
    const yLabel = document.createElementNS(svgNS, "text");
    yLabel.setAttribute("x", 13); yLabel.setAttribute("y", (top + bottom) / 2); yLabel.setAttribute("text-anchor", "middle");
    yLabel.setAttribute("transform", "rotate(-90 13 " + ((top + bottom) / 2) + ")"); yLabel.setAttribute("class", "td-position-axis-label");
    yLabel.textContent = "Weekly distance from SMA10 (ATR14 units)"; svg.appendChild(yLabel);
    points.forEach((point) => {
      const circle = document.createElementNS(svgNS, "circle");
      circle.setAttribute("cx", x(point.daily)); circle.setAttribute("cy", y(point.weekly)); circle.setAttribute("r", "4.5");
      circle.setAttribute("class", "td-position-point"); circle.setAttribute("tabindex", "0"); circle.setAttribute("role", "button");
      circle.setAttribute("aria-label", point.symbol + ": daily " + String(point.daily) + " ATR; weekly " + String(point.weekly) + " ATR; " + point.state.replace(/_/g, " ") + ". Open member record.");
      const title = document.createElementNS(svgNS, "title"); title.textContent = point.symbol + " · daily " + String(point.daily) + " ATR · weekly " + String(point.weekly) + " ATR"; circle.appendChild(title);
      const activate = () => openStockFromTheme(point.symbol);
      circle.addEventListener("click", activate);
      circle.addEventListener("keydown", (event) => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); activate(); } });
      svg.appendChild(circle);
    });
    wrap.appendChild(svg);
    return wrap;
  }

  function makeReturns(visibleMembers) {
    const summaries = analytics.summarizeReturns(visibleMembers, benchmark && benchmark.windows);
    const wrap = document.createElement("div"); wrap.className = "td-group-returns";
    const note = document.createElement("p"); note.className = "td-theme-analytics-note";
    note.textContent = "Median return by period, compared with all loaded symbols. Descriptive only, not a rank. Source: " + ((benchmark && benchmark.source) || "not stated") + " · session " + ((benchmark && benchmark.session) || "—") + ".";
    wrap.appendChild(note);
    analytics.WINDOWS.forEach((windowDef) => {
      const item = document.createElement("div"); item.className = "td-group-return-row";
      const summary = summaries[windowDef.label];
      const title = document.createElement("span"); title.textContent = windowDef.label + " · n=" + summary.covered + "/" + summary.population;
      const value = document.createElement("b");
      value.textContent = summary.medianPct === null ? "—" : (summary.medianPct >= 0 ? "+" : "") + summary.medianPct.toFixed(2) + "%";
      const delta = document.createElement("small");
      delta.textContent = summary.differencePp === null ? "market comparison unavailable" : "vs loaded-symbol median " + (summary.differencePp >= 0 ? "+" : "") + summary.differencePp.toFixed(2) + " pp";
      item.append(title, value, delta); wrap.appendChild(item);
    });
    const barNote = document.createElement("small");
    barNote.textContent = "Returns are rounded to 2 decimals. All bars share one scale.";
    wrap.appendChild(barNote);
    const maxAbs = Math.max(0, ...Object.values(summaries).map((item) => item.medianPct === null ? 0 : Math.abs(item.medianPct)));
    [...wrap.querySelectorAll(".td-group-return-row")].forEach((item, index) => {
      const summary = summaries[analytics.WINDOWS[index].label];
      const track = document.createElement("span"); track.className = "td-group-return-track"; track.setAttribute("aria-hidden", "true");
      const bar = document.createElement("i");
      if (summary.medianPct !== null && maxAbs > 0) {
        const width = Math.abs(summary.medianPct) / maxAbs * 50;
        bar.style.width = width + "%";
        if (summary.medianPct >= 0) { bar.classList.add("positive"); bar.style.left = "50%"; }
        else { bar.classList.add("negative"); bar.style.right = "50%"; }
      }
      track.appendChild(bar); item.appendChild(track);
    });
    const source = document.createElement("small");
    source.textContent = "Comparison population: " + ((benchmark && benchmark.population) || "not stated") + ". Window coverage: " + (benchmark && benchmark.windows ? analytics.WINDOWS.map((w) => w.label + " " + ((benchmark.windows[String(w.benchmark)] || {}).coveredSymbols || 0)).join(" · ") : "unavailable") + ".";
    wrap.appendChild(source);
    return wrap;
  }

  function makeTable(visible) {
    const wrap = document.createElement("div"); wrap.className = "td-theme-members-wrap";
    const table = document.createElement("table"); table.className = "td-theme-members";
    const caption = document.createElement("caption");
    caption.className = "td-theme-analytics-note";
    caption.textContent = "Selected group members · returns in percent · position distances in ATR units";
    table.appendChild(caption);
    const headers = [["symbol", "Member"], ["1D", "1D %"], ["5D", "5D %"], ["21D", "21D %"], ["63D", "63D %"], ["daily", "Daily ATR"], ["weekly", "Weekly ATR"], ["state", "Position state / reason"]];
    const thead = document.createElement("thead"), headRow = document.createElement("tr");
    headers.forEach(([key, text]) => {
      const th = document.createElement("th"), button = document.createElement("button");
      button.type = "button"; button.textContent = text + (sortKey === key ? (sortDirection === "asc" ? " ↑" : " ↓") : "");
      button.setAttribute("aria-label", "Sort members by " + text);
      button.addEventListener("click", () => {
        const focusLabel = button.getAttribute("aria-label");
        const drawer = document.getElementById("theme-drawer");
        const drawerScrollTop = drawer ? drawer.scrollTop : 0;
        const tableWrap = content.querySelector(".td-theme-members-wrap");
        const tableScrollLeft = tableWrap ? tableWrap.scrollLeft : 0;
        if (sortKey === key) sortDirection = sortDirection === "asc" ? "desc" : "asc";
        else { sortKey = key; sortDirection = key === "symbol" ? "asc" : "desc"; }
        renderContent({ focusLabel, drawerScrollTop, tableScrollLeft });
      });
      th.appendChild(button); headRow.appendChild(th);
    });
    thead.appendChild(headRow); table.appendChild(thead);
    const tbody = document.createElement("tbody");
    analytics.sortMembers(visible.members, sortKey, sortDirection).forEach((member) => {
      const tr = document.createElement("tr");
      const name = document.createElement("td"), open = document.createElement("button");
      open.type = "button"; open.className = "td-member-open"; open.textContent = member.symbol; open.title = member.name;
      open.addEventListener("click", () => openStockFromTheme(member.symbol)); name.appendChild(open); tr.appendChild(name);
      ["1D", "5D", "21D", "63D"].forEach((key) => { const td = document.createElement("td"); const v = member.returns[key]; td.textContent = v === null ? "—" : (v >= 0 ? "+" : "") + v.toFixed(2) + "%"; tr.appendChild(td); });
      [["daily", member.daily], ["weekly", member.weekly]].forEach(([key, value]) => {
        const td = document.createElement("td"); td.textContent = value === null ? "Unavailable" : (typeof value === "number" ? value.toFixed(2) : String(value));
        if (value === null && member.unavailableReason) td.title = member.unavailableReason;
        tr.appendChild(td);
      });
      const status = document.createElement("td");
      status.textContent = member.state === "unavailable" ? "Unavailable — " + member.unavailableReason : member.state.replace(/_/g, " ");
      tr.appendChild(status);
      tbody.appendChild(tr);
    });
    table.appendChild(tbody); wrap.appendChild(table);
    if (visible.members.length < visible.total) {
      const removed = document.createElement("p"); removed.className = "td-theme-analytics-note";
      removed.textContent = "The position-state filter changes this table and map together. " + visible.removedByFilter + " cohort members do not match the selected filter.";
      wrap.appendChild(removed);
    }
    return wrap;
  }

  function renderContent(restore = null) {
    const visible = analytics.filterGroupSnapshot(snapshot, select.value);
    content.replaceChildren(makePositionMap(visible), makeReturns(visible.members), makeTable(visible));
    if (restore && restore.focusLabel) {
      const restoreView = () => {
        const drawer = document.getElementById("theme-drawer");
        if (drawer) drawer.scrollTop = restore.drawerScrollTop;
        const tableWrap = content.querySelector(".td-theme-members-wrap");
        if (tableWrap) tableWrap.scrollLeft = restore.tableScrollLeft;
        const controls = content.querySelectorAll(".td-theme-members th button");
        const focusTarget = Array.from(controls).find((control) => control.getAttribute("aria-label") === restore.focusLabel);
        if (focusTarget) {
          try { focusTarget.focus({ preventScroll: true }); }
          catch (_) { focusTarget.focus(); }
        }
      };
      restoreView();
    }
  }
  select.addEventListener("change", renderContent);
  renderContent();
  return host;
}

function themeMetaByName(themeName, grain = "sub_industry") {
  return themeArrayForGrain(grain).find((t) => t && t.name === themeName && t.grain === grain) || null;
}

function classifySetupFamily(r) {
  try {
    const st = Array.isArray(r.setups) ? r.setups.map((s) => String(s || "").toUpperCase()) : [];
    const pf = String(r.planFamily || "").toUpperCase();
    const all = st.concat(pf ? [pf] : []);
    if (r.epCatalyst === true || all.some((x) => x === "EP" || x.indexOf("EP_") === 0 || x === "DAY1_EP" || x === "DELAYED_EP")) return "EP";
    if (r.ipo) return "IPO";
    if (all.some((x) => x.indexOf("PULLBACK") >= 0 || x === "MA_RECLAIM" || x === "MA_PULLBACK")) return "Pullback";
    if (all.some((x) => x.indexOf("BREAK") >= 0 || x === "BASE_ON_BASE" || x === "HVC_RECLAIM" || /\bBO\b/.test(x))) return "Breakout";
    if (all.length) return "Other";
  } catch (_) {}
  return null;
}

function displaySetupTag(tag) {
  const key = String(tag || "").toUpperCase();
  const labels = {
    IPO_BREAKOUT: "IPO base breakout",
    IPO_SETUP: "IPO base setup",
    HVC_RECLAIM: "HVC reclaim · cost-basis reclaim",
    BASE_ON_BASE: "Base on base",
  };
  return labels[key] || key.replace(/_/g, " ").toLowerCase();
}

function fmtSigned(v, digits) {
  if (v === null || v === undefined || !isFinite(Number(v))) return "—";
  const n = Number(v);
  const d = digits == null ? 1 : digits;
  return (n >= 0 ? "+" : "") + n.toFixed(d);
}

function paintTdStrengthStrip(meta) {
  const wrap = document.createElement("div");
  wrap.className = "td-rs-strip";
  wrap.setAttribute("data-el", "td-rs-strip");
  const windows = [
    { l: "1D", v: meta && meta.medianRel1d },
    { l: "5D", v: meta && meta.medianRel5d },
    { l: "20D", v: meta && meta.medianRel20d },
    { l: "63D", v: meta && meta.medianRel63d }
  ];
  const maxAbs = Math.max(4, ...windows.map((w) => (isFinite(Number(w.v)) ? Math.abs(Number(w.v)) : 0)));
  windows.forEach((w) => {
    const cell = document.createElement("div");
    cell.className = "td-rs-cell";
    const lab = document.createElement("div");
    lab.className = "td-mini-lab";
    lab.textContent = w.l;
    cell.appendChild(lab);
    const bar = document.createElement("div");
    bar.className = "td-rs-bar";
    const fill = document.createElement("i");
    if (w.v === null || w.v === undefined || !isFinite(Number(w.v))) {
      fill.style.width = "0%";
      fill.className = "na";
    } else {
      const pct = Math.max(0, Math.min(100, (Math.abs(Number(w.v)) / maxAbs) * 100));
      fill.style.width = pct.toFixed(0) + "%";
      fill.className = Number(w.v) >= 0 ? "up" : "down";
    }
    bar.appendChild(fill);
    cell.appendChild(bar);
    const val = document.createElement("div");
    val.className = "td-rs-val " + ((Number(w.v) >= 0) ? "up" : "down");
    val.textContent = (w.v === null || w.v === undefined || !isFinite(Number(w.v))) ? "—" : (fmtSigned(w.v, 1) + "pp");
    cell.appendChild(val);
    wrap.appendChild(cell);
  });
  return wrap;
}

function paintThemeWindowBump(themes, grain, focusName, allowOpen) {
  const host = document.createElement("div");
  host.className = "theme-window-bump";
  host.setAttribute("data-el", "theme-window-rank-bump");
  /* This ran as ONE 68-word method paragraph in primary content, above the chart.
     Per the copy contract the primary line answers the question and the exact
     definition lives in a named disclosure - so the method is preserved verbatim
     behind a labelled toggle rather than deleted. Nothing is removed from the
     product; it is moved from "always in your face" to "one click away". */
  const note = document.createElement("div");
  note.className = "theme-window-bump-note";
  note.textContent = "Ranked against other groups at the same level, by how much this group moved today. Rank 1 is strongest.";
  const howBtn = document.createElement("button");
  howBtn.type = "button";
  howBtn.className = "theme-window-bump-how";
  howBtn.setAttribute("aria-expanded", "false");
  howBtn.setAttribute("aria-controls", "theme-window-bump-detail");
  howBtn.textContent = "How this is measured";
  const detail = document.createElement("div");
  detail.id = "theme-window-bump-detail";
  detail.className = "theme-window-bump-detail";
  detail.hidden = true;
  detail.textContent = "Each window ranks a theme against eligible themes at the same group level (sector, industry, or sub-industry). For 1-day and 5-day windows, the value is the median theme return minus the market median return, in percentage points. Rank 1 is strongest; tied returns share a rank. The eligible group can differ by window, and a missing window breaks the line. This is a current comparison, not dated rank history.";
  howBtn.addEventListener("click", function () {
    const openNow = detail.hidden;
    detail.hidden = !openNow;
    howBtn.setAttribute("aria-expanded", String(openNow));
    howBtn.textContent = openNow ? "Hide the measurement detail" : "How this is measured";
  });
  host.appendChild(note);
  host.appendChild(howBtn);
  host.appendChild(detail);
  const key = document.createElement("div");
  key.className = "theme-window-bump-key";
  key.setAttribute("aria-label", "Chart key");
  key.innerHTML = '<span class="is-selected">Selected or hovered theme</span><span class="is-context">Other themes for comparison</span>';
  host.appendChild(key);

  const source = Array.isArray(themes) ? themes.filter((theme) => theme && theme.grain === grain) : [];
  const rankFor = (theme, key) => {
    const ranks = Array.isArray(theme && theme.windowRanks) ? theme.windowRanks : [];
    const entry = ranks.find((rank) => rank && rank.key === key);
    return entry && Number.isInteger(entry.rank) && entry.rank > 0 &&
      Number.isInteger(entry.eligibleThemeCount) && entry.eligibleThemeCount > 0
      ? entry : null;
  };
  const candidates = source.filter((theme) => rankFor(theme, "63d"))
    .sort((a, b) => rankFor(a, "63d").rank - rankFor(b, "63d").rank || String(a.name).localeCompare(String(b.name)));
  let shown = candidates.slice(0, 14);
  const focus = focusName ? source.find((theme) => theme.name === focusName) : null;
  if (focus && !shown.includes(focus) && rankFor(focus, "63d")) shown = [...shown.slice(0, 13), focus];
  if (!shown.length) {
    const empty = document.createElement("div");
    empty.className = "muted";
    empty.textContent = "Cross-window ranks unavailable: no eligible 63-session theme returns.";
    host.appendChild(empty);
    return host;
  }

  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.classList.add("theme-window-bump-svg");
  svg.setAttribute("viewBox", "0 0 700 226");
  svg.setAttribute("role", "group");
  svg.setAttribute("aria-label", "Current-session return ranks versus eligible themes for " + shown.map((theme) => String(theme.name)).join(", "));
  const keys = ["1d", "5d", "20d", "63d"];
  const labels = ["1D", "5D", "20D ≈ 1M", "63D ≈ 3M"];
  const xs = [100, 280, 460, 640];
  const top = 25, bottom = 184;
  const yFor = (entry) => top + ((entry.rank - 1) / Math.max(1, entry.eligibleThemeCount - 1)) * (bottom - top);
  const addSvgText = (parent, x, y, text, className) => {
    const node = document.createElementNS(ns, "text");
    node.setAttribute("x", String(x));
    node.setAttribute("y", String(y));
    if (className) node.setAttribute("class", className);
    node.textContent = text;
    parent.appendChild(node);
  };
  labels.forEach((label, i) => addSvgText(svg, xs[i], 15, label, "theme-window-bump-axis"));
  addSvgText(svg, 10, top + 4, "#1", "theme-window-bump-axis theme-window-bump-best");
  addSvgText(svg, 10, bottom, "lowest shown", "theme-window-bump-axis theme-window-bump-lower");

  const clearHover = () => {
    document.querySelectorAll("[data-theme-name].theme-rank-hover").forEach((node) => node.classList.remove("theme-rank-hover"));
    svg.querySelectorAll(".theme-window-bump-item.is-active").forEach((node) => node.classList.remove("is-active"));
  };
  const setHover = (name, item) => {
    clearHover();
    document.querySelectorAll("[data-theme-name]").forEach((node) => {
      if (node.getAttribute("data-theme-name") === name) node.classList.add("theme-rank-hover");
    });
    item.classList.add("is-active");
  };

  const itemByTheme = new Map();
  shown.forEach((theme) => {
    const entries = keys.map((key) => rankFor(theme, key));
    const item = document.createElementNS(ns, "g");
    item.setAttribute("class", "theme-window-bump-item" + (theme.name === focusName ? " is-focused" : ""));
    item.setAttribute("data-theme-name", String(theme.name));
    item.setAttribute("tabindex", "0");
    item.setAttribute("role", "button");
    const description = entries.map((entry, i) => labels[i] + " " + (entry ? ("#" + entry.rank + "/" + entry.eligibleThemeCount) : "unavailable")).join("; ");
    item.setAttribute("aria-label", String(theme.name) + "; " + description);
    for (let i = 0; i < entries.length - 1; i++) {
      if (!entries[i] || !entries[i + 1]) continue;
      const line = document.createElementNS(ns, "line");
      line.setAttribute("x1", String(xs[i]));
      line.setAttribute("y1", String(yFor(entries[i])));
      line.setAttribute("x2", String(xs[i + 1]));
      line.setAttribute("y2", String(yFor(entries[i + 1])));
      line.setAttribute("class", "theme-window-bump-line");
      item.appendChild(line);
    }
    entries.forEach((entry, i) => {
      if (!entry) return;
      const circle = document.createElementNS(ns, "circle");
      circle.setAttribute("cx", String(xs[i]));
      circle.setAttribute("cy", String(yFor(entry)));
      circle.setAttribute("r", "3.5");
      circle.setAttribute("class", "theme-window-bump-point");
      item.appendChild(circle);
    });
    const title = document.createElementNS(ns, "title");
    title.textContent = String(theme.name) + " · " + description;
    item.appendChild(title);
    item.addEventListener("pointerenter", () => setHover(String(theme.name), item));
    item.addEventListener("pointerleave", clearHover);
    item.addEventListener("focus", () => setHover(String(theme.name), item));
    item.addEventListener("blur", clearHover);
    item.addEventListener("click", () => { if (allowOpen) openThemeDrawer(theme.name, grain); });
    item.addEventListener("keydown", (ev) => {
      if (allowOpen && (ev.key === "Enter" || ev.key === " ")) {
        ev.preventDefault();
        openThemeDrawer(theme.name, grain);
      }
    });
    svg.appendChild(item);
    itemByTheme.set(String(theme.name), item);
  });
  const chartScroll = document.createElement("div");
  chartScroll.className = "theme-window-bump-chart-scroll";
  chartScroll.appendChild(svg);
  host.appendChild(chartScroll);
  const legend = document.createElement("div");
  legend.className = "theme-window-bump-legend";
  shown.forEach((theme) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "theme-window-bump-name" + (theme.name === focusName ? " is-focused" : "");
    button.dataset.themeName = String(theme.name);
    button.textContent = String(theme.name);
    button.title = "Highlight " + String(theme.name) + " across visible theme cards and rows";
    button.addEventListener("pointerenter", () => {
      const item = itemByTheme.get(String(theme.name));
      if (item) setHover(String(theme.name), item);
    });
    button.addEventListener("pointerleave", clearHover);
    button.addEventListener("focus", () => {
      const item = itemByTheme.get(String(theme.name));
      if (item) setHover(String(theme.name), item);
    });
    button.addEventListener("blur", clearHover);
    button.addEventListener("click", () => { if (allowOpen) openThemeDrawer(theme.name, grain); });
    legend.appendChild(button);
  });
  host.appendChild(legend);
  const footer = document.createElement("div");
  footer.className = "theme-window-bump-footer";
  footer.textContent = "Up to 14 of the strongest 63-day ranks. Each point is one group, compared with the other groups at the same level.";
  host.appendChild(footer);
  return host;
}

function paintTdRankLine(meta) {
  const el = document.createElement("div");
  el.className = "td-rs-ranks";
  if (!meta) { el.textContent = "RS ranks —"; return el; }
  const parts = [];
  if (meta.rankRs63 != null) parts.push("3-month rank #" + meta.rankRs63);
  if (meta.rankRs20 != null) parts.push("1-month rank #" + meta.rankRs20);
  if (meta.rankDelta5d != null) {
    const d = Number(meta.rankDelta5d);
    parts.push("Legacy file-position rank Δ " + (d > 0 ? "+" + d : String(d)) + " · provisional");
  }
  el.textContent = parts.length ? parts.join("  ·  ") : "RS ranks not in payload";
  // Dated rank history is rendered separately; this legacy file-position delta is not its endpoint comparison.
  return el;
}

function paintTdMoney(meta) {
  const wrap = document.createElement("div");
  wrap.className = "td-money-bars";
  wrap.setAttribute("data-el", "td-theme-money-bars");
  if (!meta) { wrap.textContent = "All-theme money metrics unavailable"; return wrap; }
  const themes = themeArrayForGrain(meta.grain);
  const peers = themes.filter((t) => t && t.grain === meta.grain);
  const turnoverValues = peers.filter((t) => t.turnoverCr !== null && t.turnoverCr !== undefined && String(t.turnoverCr).trim() !== "")
    .map((t) => Number(t.turnoverCr)).filter(Number.isFinite).sort((a, b) => a - b);
  const p95 = turnoverValues.length ? turnoverValues[Math.min(turnoverValues.length - 1, Math.ceil(turnoverValues.length * 0.95) - 1)] : null;
  const specs = [
    { key: "turnoverCr", label: "Group turnover · ₹Cr", value: meta.turnoverCr, max: p95, ref: "95th percentile among eligible themes at this group level · n=" + turnoverValues.length },
    { key: "themeRvol", label: "All-theme rVol · ×", value: meta.themeRvol, max: 2, ref: "1× reference · 2× display cap" }
  ];
  specs.forEach((spec) => {
    const row = document.createElement("div");
    row.className = "td-money-row";
    const head = document.createElement("div");
    head.className = "td-money-head";
    const label = document.createElement("span");
    label.textContent = spec.label;
    const value = document.createElement("b");
    const valid = spec.value !== null && spec.value !== undefined && Number.isFinite(Number(spec.value));
    value.textContent = valid ? (spec.key === "turnoverCr" ? Number(spec.value).toFixed(1) : Number(spec.value).toFixed(1) + "×") : "unavailable";
    head.append(label, value);
    row.appendChild(head);
    const track = document.createElement("div");
    track.className = "td-money-track" + (spec.key === "themeRvol" ? " is-rvol" : "");
    track.setAttribute("role", "img");
    const fill = document.createElement("i");
    if (valid && Number.isFinite(Number(spec.max)) && Number(spec.max) > 0) {
      const pct = Math.max(0, Math.min(100, Number(spec.value) / Number(spec.max) * 100));
      fill.style.width = pct.toFixed(2) + "%";
      if (Number(spec.value) > Number(spec.max)) fill.classList.add("over");
      track.setAttribute("aria-label", spec.label + ": " + value.textContent + "; scale " + spec.ref + (Number(spec.value) > Number(spec.max) ? "; above display scale" : ""));
    } else {
      fill.className = "na";
      track.setAttribute("aria-label", spec.label + " unavailable; scale " + spec.ref);
    }
    track.appendChild(fill);
    const reference = document.createElement("small");
    reference.textContent = spec.ref;
    row.append(track, reference);
    wrap.appendChild(row);
  });
  const scope = document.createElement("p");
  scope.className = "td-money-scope";
  const grainLabel = meta.grain === "sub_industry" ? "sub-industry" : meta.grain;
  scope.textContent = "Full-" + grainLabel + " aggregates; not the currently filtered card members.";
  wrap.appendChild(scope);
  return wrap;
}

function paintTdWaffles(members, lowSample) {
  const wrap = document.createElement("div");
  wrap.className = "td-waffles";
  wrap.setAttribute("data-el", "td-participation-waffle");
  if (lowSample) {
    const na = document.createElement("div");
    na.className = "muted";
    na.style.fontSize = "11px";
    na.style.fontFamily = "var(--font-num, monospace)";
    na.textContent = "n/a (fewer than 5 names)";
    wrap.appendChild(na);
    return wrap;
  }
  const specs = [
    { key: "above20", label: "above 20DMA", short: "20" },
    { key: "above50", label: "above 50DMA", short: "50" },
    { key: "above200", label: "above 200DMA", short: "200" }
  ];
  const reduced = themeDrawerReducedMotion();
  specs.forEach((sp, si) => {
    let elig = 0, on = 0;
    members.forEach((r) => {
      const v = r[sp.key];
      if (v === null || v === undefined) return;
      elig++;
      if (v) on++;
    });
    const card = document.createElement("div");
    card.className = "td-waffle";
    const lab = document.createElement("div");
    lab.className = "td-waffle-lab";
    if (!elig) {
      lab.textContent = sp.label + " · not on members";
      card.appendChild(lab);
      wrap.appendChild(card);
      return;
    }
    const pct = (100 * on) / elig;
    const filled = Math.max(0, Math.min(100, Math.round(pct)));
    lab.textContent = sp.label + " · " + (Math.round(pct * 10) / 10) + "% of " + elig;
    card.appendChild(lab);
    const grid = document.createElement("div");
    grid.className = "td-waffle-grid";
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", filled + " of 100 ≈ " + sp.label);
    for (let i = 0; i < 100; i++) {
      const cell = document.createElement("i");
      cell.className = i < filled ? "w-on" : "w-off";
      cell.style.setProperty("--w-delay", (si * 30 + i * 3) + "ms");
      if (reduced) cell.classList.add("no-motion");
      cell.title = (i < filled)
        ? ((i + 1) + " of 100 ≈ " + filled + "% " + sp.label + " (n=" + elig + ")")
        : (filled + " of 100 filled · " + sp.label);
      grid.appendChild(cell);
    }
    card.appendChild(grid);
    wrap.appendChild(card);
  });
  return wrap;
}

function paintTdAdvDec(members, period) {
  const wrap = document.createElement("div");
  wrap.className = "td-advdec";
  let adv = 0, dec = 0, flat = 0;
  members.forEach((r) => {
    const v = valueOf(r, period);
    if (v === null || v === undefined || !isFinite(Number(v))) return;
    if (Number(v) > 0) adv++;
    else if (Number(v) < 0) dec++;
    else flat++;
  });
  const tot = adv + dec + flat;
  wrap.textContent = "adv " + adv + " / dec " + dec + (flat ? (" / flat " + flat) : "") + " · window " + (PERIOD_LABEL[period] || (period + "d"));
  if (tot > 0) {
    const bar = document.createElement("div");
    bar.className = "td-advdec-bar";
    const u = document.createElement("i");
    u.className = "up";
    u.style.width = ((100 * adv) / tot).toFixed(1) + "%";
    const d = document.createElement("i");
    d.className = "down";
    d.style.width = ((100 * dec) / tot).toFixed(1) + "%";
    bar.appendChild(u);
    bar.appendChild(d);
    wrap.appendChild(bar);
  }
  return wrap;
}

function paintTdDotStrip(members, period) {
  const host = document.createElement("div");
  host.className = "td-dots";
  host.setAttribute("data-el", "td-member-dots");
  const pts = members.map((r) => {
    const v = valueOf(r, period);
    return { r, v: (v === null || v === undefined || !isFinite(Number(v))) ? null : Number(v) };
  }).filter((p) => p.v !== null);
  if (!pts.length) {
    host.innerHTML = '<div class="muted" style="font-size:11px">member returns not available for this window</div>';
    return host;
  }
  const vals = pts.map((p) => p.v);
  let min = Math.min(...vals, 0), max = Math.max(...vals, 0);
  if (min === max) { min -= 1; max += 1; }
  const w = 520, h = 46, pad = 20;
  const x = (v) => pad + ((v - min) / (max - min)) * (w - 2 * pad);
  const x0 = x(0);
  let circles = "";
  pts.forEach((p) => {
    const cx = x(p.v).toFixed(1);
    const fill = p.v >= 0 ? "var(--up)" : "var(--down)";
    circles += '<circle class="td-dot" data-sym="' + String(p.r.s).replace(/"/g, "") + '" cx="' + cx + '" cy="22" r="4.5" fill="' + fill + '" opacity="0.8" role="button" tabindex="0" aria-label="Open ' + p.r.s + ", " + fmtSigned(p.v, 2) + '%">' +
      "<title>" + p.r.s + " " + fmtSigned(p.v, 2) + "%</title></circle>";
  });
  host.innerHTML = '<svg viewBox="0 0 ' + w + " " + h + '" width="100%" height="46" role="img" aria-label="Member return dispersion; selectable points open their stock">' +
    '<line x1="' + x0.toFixed(1) + '" y1="8" x2="' + x0.toFixed(1) + '" y2="36" stroke="var(--sig-ink)" stroke-width="1"/>' +
    circles + '</svg>';
  const caption = document.createElement("div");
  caption.className = "td-dots-caption";
  caption.textContent = "Member return dispersion · 0 line · activate a point to open its stock.";
  host.appendChild(caption);
  const memberPicker = document.createElement("details");
  memberPicker.className = "td-member-picker";
  const pickerLabel = document.createElement("summary");
  pickerLabel.textContent = "Open any member (points may overlap)";
  const options = document.createElement("div");
  options.className = "td-member-picker-options";
  pts.forEach((p) => {
    const option = document.createElement("button");
    option.type = "button";
    option.className = "td-member-picker-option";
    option.dataset.sym = String(p.r.s);
    option.textContent = String(p.r.s) + " · " + fmtSigned(p.v, 2) + "%";
    option.addEventListener("click", (ev) => {
      ev.stopPropagation();
      openStockFromTheme(option.dataset.sym);
    });
    options.appendChild(option);
  });
  memberPicker.append(pickerLabel, options);
  host.appendChild(memberPicker);
  host.querySelectorAll(".td-dot").forEach((c) => {
    const open = (ev) => {
      ev.stopPropagation();
      const sym = c.getAttribute("data-sym");
      if (sym) openStockFromTheme(sym);
    };
    c.addEventListener("click", open);
    c.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); open(ev); } });
  });
  return host;
}

function paintTdSetupStack(members) {
  const host = document.createElement("div");
  host.setAttribute("data-el", "td-setup-stack");
  const order = ["Breakout", "Pullback", "EP", "IPO", "Other"];
  const colors = {
    Breakout: "var(--up)",
    Pullback: "var(--ramp-7, #F59E0B)",
    EP: "var(--sig-cobalt, #1F3BFF)",
    IPO: "var(--ink-3, #5c5c5c)",
    Other: "var(--hover, #E8E3D8)"
  };
  const counts = { Breakout: 0, Pullback: 0, EP: 0, IPO: 0, Other: 0 };
  members.forEach((r) => {
    const f = classifySetupFamily(r);
    if (f && counts[f] != null) counts[f]++;
  });
  const total = order.reduce((a, k) => a + counts[k], 0);
  const stack = document.createElement("div");
  stack.className = "td-setup-stack";
  if (!total) {
    host.innerHTML = '<div class="muted" style="font-size:11px">no setup-family tags on members</div>';
    return host;
  }
  order.forEach((k) => {
    if (!counts[k]) return;
    const i = document.createElement("i");
    i.style.width = ((100 * counts[k]) / total).toFixed(2) + "%";
    i.style.background = colors[k];
    i.title = k + " " + counts[k];
    stack.appendChild(i);
  });
  host.appendChild(stack);
  const legend = document.createElement("div");
  legend.className = "td-setup-legend";
  order.forEach((k) => {
    const span = document.createElement("span");
    span.innerHTML = '<i style="background:' + colors[k] + '"></i>' + k + " " + counts[k];
    legend.appendChild(span);
  });
  host.appendChild(legend);
  return host;
}

function paintTdRankHistory(meta, grain = "sub_industry") {
  const host = document.createElement("div");
  host.className = "td-rank-history";
  host.setAttribute("data-el", "td-rank-history");
  const points = grain === "sub_industry" && Array.isArray(meta && meta.rankHistory) ? meta.rankHistory : [];
  const note = document.createElement("div");
  note.className = "td-rank-history-note";
  note.textContent = grain === "sub_industry"
    ? "Sub-industry rank by median 63-session RS · dates are observed local build sessions, not a verified exchange calendar."
    : "Dated rank snapshots are currently available only for sub-industries; no parent-grain history is inferred.";
  host.appendChild(note);
  const unverified = points.some((point) => point.coverageStatus === "legacy-unverified");
  const coverage = document.createElement("div");
  coverage.className = "td-rank-history-coverage";
  const knownGaps = points.some((point) => point.coverageStatus === "known-incomplete-source");
  const missingSnapshots = points.some((point) => point.source === "missing");
  const coverageNotes = [];
  if (knownGaps) coverageNotes.push("Exact source snapshots independently flagged incomplete are chart gaps; raw ranks remain in the inspection table.");
  if (missingSnapshots) coverageNotes.push("Missing observed snapshot sessions are chart gaps; no rank is carried forward.");
  if (unverified) coverageNotes.push("Legacy snapshot ranks are raw observations; their universe coverage is unverified, so no quartile/persistence claim is made.");
  if (!coverageNotes.length) coverageNotes.push(grain === "sub_industry"
    ? "Rank quartiles require a complete per-session sub-industry universe manifest."
    : "No parent-grain dated rank history is available; no sub-industry history is substituted.");
  coverage.textContent = coverageNotes.join(" ");
  host.appendChild(coverage);
  if (meta && Number.isFinite(Number(meta.rankPersist)) && meta.rankPersist >= 3) {
    const persist = document.createElement("div");
    persist.className = "td-rank-history-persist";
    persist.textContent = "Same rank quartile across " + meta.rankPersist + " verified observed sessions";
    host.appendChild(persist);
  }
  if (!points.length) {
    const empty = document.createElement("div");
    empty.className = "muted";
    empty.textContent = grain === "sub_industry"
      ? "No dated rank snapshots are available for this sub-industry."
      : "No dated rank snapshots are available for this parent grain.";
    host.appendChild(empty);
    return host;
  }

  const hasPlotRank = (point) => point && point.plotRank !== null && point.plotRank !== undefined && point.plotRank !== "" && Number.isFinite(Number(point.plotRank));
  const measured = points.filter(hasPlotRank);
  if (!measured.length) {
    const empty = document.createElement("div");
    empty.className = "muted";
    empty.textContent = "No rank point has verified or source-only plotting permission.";
    host.appendChild(empty);
  } else {
    const width = 520, height = 138, padX = 20, padY = 12;
    const maxRank = Math.max(1, ...measured.map((point) => Number(point.plotRank)));
    const xAt = (index) => points.length < 2 ? width / 2 : padX + index * (width - 2 * padX) / (points.length - 1);
    const yAt = (rank) => padY + ((Number(rank) - 1) / Math.max(1, maxRank - 1)) * (height - 2 * padY);
    const svgTitle = (value) => String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const parts = [];
    points.forEach((point, index) => {
      const previous = points[index - 1];
      if (previous && previous.coverageStatus === "complete" && point.coverageStatus === "complete" &&
          hasPlotRank(previous) && hasPlotRank(point)) {
        parts.push('<line x1="' + xAt(index - 1).toFixed(1) + '" y1="' + yAt(previous.plotRank).toFixed(1) +
          '" x2="' + xAt(index).toFixed(1) + '" y2="' + yAt(point.plotRank).toFixed(1) +
          '" stroke="var(--sig-cobalt)" stroke-width="2"/>');
      }
      if (point.coverageStatus === "known-incomplete-source" || point.source === "missing" || point.coverageStatus === "incomplete") {
        parts.push('<line x1="' + xAt(index).toFixed(1) + '" y1="' + padY + '" x2="' + xAt(index).toFixed(1) +
          '" y2="' + (height - padY) + '" stroke="var(--sig-amber-bright)" stroke-width="1.5" stroke-dasharray="3 3"><title>' +
          svgTitle(point.date + ": " + point.coverageStatus + " · " + (point.observedNameCount || 0) + " observed names") +
          '</title></line>');
      }
      if (!hasPlotRank(point)) return;
      const verified = point.coverageStatus === "complete";
      const radius = index === points.length - 1 ? 5 : 3.5;
      const rankTitle = point.date + ": raw rank " + (point.rank == null ? "unavailable" : "#" + point.rank) +
        "; plotted rank #" + point.plotRank + "; " + point.coverageStatus +
        (point.expectedNameCount == null ? "" : "; " + point.observedNameCount + "/" + point.expectedNameCount + " names");
      parts.push('<circle cx="' + xAt(index).toFixed(1) + '" cy="' + yAt(point.plotRank).toFixed(1) +
        '" r="' + radius + '" fill="' + (verified ? "var(--sig-cobalt)" : "var(--sig-paper)") +
        '" stroke="' + (verified ? "var(--sig-cobalt)" : "var(--sig-muted)") + '" stroke-width="2"><title>' +
        svgTitle(rankTitle) + '</title></circle>');
    });
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("width", "100%");
    svg.setAttribute("height", String(height));
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Dated median 63-session relative-strength ranks: " + points.map((point) =>
      point.date + " " + (point.rank == null ? "rank unavailable" : "rank " + point.rank) + " (" + point.coverageStatus + ")").join("; "));
    svg.innerHTML = parts.join("");
    host.appendChild(svg);
    const axis = document.createElement("div");
    axis.className = "td-rank-history-axis";
    axis.innerHTML = "<span>#1 = strongest</span><span>#" + maxRank + " = lowest displayed rank</span>";
    host.appendChild(axis);
    const dateRange = document.createElement("div");
    dateRange.className = "td-rank-history-date-range";
    const firstDate = document.createElement("span");
    firstDate.textContent = points[0].date;
    const lastDate = document.createElement("span");
    lastDate.textContent = points[points.length - 1].date;
    dateRange.append(firstDate, lastDate);
    host.appendChild(dateRange);
    const legend = document.createElement("div");
    legend.className = "td-rank-history-legend";
    legend.innerHTML = '<span><i class="verified"></i> verified universe</span><span><i class="raw"></i> legacy raw rank</span><span><i class="gap"></i> known/missing coverage gap</span>';
    host.appendChild(legend);
  }

  const details = document.createElement("details");
  details.className = "td-rank-history-table-wrap";
  const summary = document.createElement("summary");
  summary.textContent = "Inspect " + points.length + " observed sessions and coverage";
  details.appendChild(summary);
  const table = document.createElement("table");
  table.className = "td-rank-history-table";
  table.innerHTML = "<thead><tr><th>Observed session</th><th>Source rank</th><th>Universe coverage</th></tr></thead>";
  const tbody = document.createElement("tbody");
  points.forEach((point) => {
    const tr = document.createElement("tr");
    [point.date, point.rank == null ? "—" : "#" + point.rank, point.coverageStatus +
      (point.observedNameCount == null ? "" : " · " + point.observedNameCount + " observed names") +
      (point.expectedNameCount == null ? "" : ", " + point.expectedNameCount + " expected") +
      (point.coverageReason ? " · " + point.coverageReason : "")]
      .forEach((value) => { const td = document.createElement("td"); td.textContent = String(value); tr.appendChild(td); });
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  details.appendChild(table);
  host.appendChild(details);
  return host;
}

function paintTdSlope(members, period) {
  const host = document.createElement("div");
  host.className = "td-slope";
  host.setAttribute("data-el", "td-slope");
  const scored = members
    .filter((r) => typeof r.rs63Pctile === "number" && isFinite(r.rs63Pctile))
    .slice()
    .sort((a, b) => b.rs63Pctile - a.rs63Pctile);
  const leaders = scored.slice(0, 5);
  const laggards = scored.slice(-3).reverse();
  const picks = leaders.concat(laggards.filter((r) => !leaders.includes(r)));
  const lab = document.createElement("div");
  lab.className = "td-slope-lab";
  lab.textContent = "Cross-horizon returns · 63-session → " + (PERIOD_LABEL[period] || (period + "d")) +
    " return (%) · selected by RS63 percentile; not a historical rank series";
  host.appendChild(lab);
  if (picks.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = "need ≥2 members with rs63Pctile for slope";
    host.appendChild(m);
    return host;
  }
  const series = picks.map((r) => {
    const v0 = (typeof r.c63 === "number" && isFinite(r.c63)) ? r.c63 : null;
    const v1raw = valueOf(r, period);
    const v1 = (v1raw === null || v1raw === undefined || !isFinite(Number(v1raw))) ? null : Number(v1raw);
    return { r, v0, v1 };
  }).filter((s) => s.v0 !== null && s.v1 !== null);
  if (series.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = "c63 / window returns missing for slope";
    host.appendChild(m);
    return host;
  }
  const vals = series.flatMap((s) => [s.v0, s.v1]);
  let vmin = Math.min(...vals), vmax = Math.max(...vals);
  if (vmin === vmax) { vmin -= 1; vmax += 1; }
  const w = 520, h = 160, pad = 28;
  const y = (v) => pad + (1 - (v - vmin) / (vmax - vmin)) * (h - 2 * pad);
  const x0 = pad, x1 = w - pad;
  let lines = "";
  series.forEach((s) => {
    const col = s.v1 >= 0 ? "var(--up)" : "var(--down)";
    const y0 = y(s.v0).toFixed(1), y1 = y(s.v1).toFixed(1);
    lines += '<line x1="' + x0 + '" y1="' + y0 + '" x2="' + x1 + '" y2="' + y1 + '" stroke="' + col + '" stroke-width="2"/>';
    lines += '<circle cx="' + x0 + '" cy="' + y0 + '" r="4" fill="' + col + '" stroke="var(--sig-paper)" stroke-width="1"/>';
    lines += '<circle cx="' + x1 + '" cy="' + y1 + '" r="4" fill="' + col + '" stroke="var(--sig-paper)" stroke-width="1"/>';
  });
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", "160");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = lines;
  host.appendChild(svg);
  const axis = document.createElement("div");
  axis.className = "td-slope-axis";
  axis.innerHTML = "<span>63D median-relative · start</span><span>" + String(PERIOD_LABEL[period] || period + "D") + " median-relative · end</span>";
  host.appendChild(axis);
  const list = document.createElement("ul");
  list.className = "td-slope-values";
  list.setAttribute("aria-label", "Selected theme members and the two displayed cross-horizon returns");
  series.forEach((s) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = s.r.s + " · " + fmtSigned(s.v0, 1) + "pp → " + fmtSigned(s.v1, 1) + "pp";
    btn.setAttribute("aria-label", "Open " + s.r.s + ". 63-session median-relative return " + fmtSigned(s.v0, 1) + " percentage points; selected-window median-relative return " + fmtSigned(s.v1, 1) + " percentage points.");
    btn.addEventListener("click", (ev) => { ev.stopPropagation(); openStockFromTheme(s.r.s); });
    li.appendChild(btn);
    list.appendChild(li);
  });
  host.appendChild(list);
  return host;
}

function paintTdRrg(meta) {
  const host = document.createElement("div");
  host.className = "td-rrg";
  host.setAttribute("data-el", "td-rrg");
  const sectorName = meta && meta.sector;
  const sectors = (DATA && DATA.rrg && Array.isArray(DATA.rrg.sectors)) ? DATA.rrg.sectors : [];
  const sec = sectorName ? sectors.find((s) => s.sector === sectorName) : null;
  if (!sec || !Array.isArray(sec.tail) || sec.tail.length < 2) {
    const m = document.createElement("div");
    m.className = "muted";
    m.style.fontSize = "11px";
    m.textContent = sectorName
      ? ("Past sector data for parent \"" + sectorName + "\" is not included in this source")
      : "parent sector / RRG not available";
    host.appendChild(m);
    return host;
  }
  const cap = document.createElement("div");
  cap.className = "td-rrg-cap";
  cap.textContent = "Sector strength history (RRG, parent: " + sec.sector + ") · " + (sec.quadrant || "—");
  host.appendChild(cap);
  const w = 260, h = 180, pad = 16;
  const xs = sec.tail.map((p) => p.x), ys = sec.tail.map((p) => p.y);
  let xmin = Math.min(...xs, 100), xmax = Math.max(...xs, 100);
  let ymin = Math.min(...ys, 100), ymax = Math.max(...ys, 100);
  const dx = Math.max(4, xmax - xmin), dy = Math.max(4, ymax - ymin);
  xmin -= dx * 0.1; xmax += dx * 0.1; ymin -= dy * 0.1; ymax += dy * 0.1;
  const px = (x) => pad + ((x - xmin) / (xmax - xmin)) * (w - 2 * pad);
  const py = (y) => pad + (1 - (y - ymin) / (ymax - ymin)) * (h - 2 * pad);
  const cx = px(100), cy = py(100);
  let path = "";
  sec.tail.forEach((p, i) => {
    path += (i === 0 ? "M" : "L") + px(p.x).toFixed(1) + "," + py(p.y).toFixed(1);
  });
  const last = sec.tail[sec.tail.length - 1];
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 " + w + " " + h);
  svg.setAttribute("width", "100%");
  svg.setAttribute("height", "180");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Sector relative rotation graph tail with RS-Ratio horizontal axis and RS-Momentum vertical axis");
  svg.innerHTML =
    '<rect x="0" y="0" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--sig-cobalt)" opacity="0.06"/>' +
    '<rect x="' + (w / 2) + '" y="0" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--up)" opacity="0.08"/>' +
    '<rect x="0" y="' + (h / 2) + '" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--down)" opacity="0.08"/>' +
    '<rect x="' + (w / 2) + '" y="' + (h / 2) + '" width="' + (w / 2) + '" height="' + (h / 2) + '" fill="var(--warn,#B45309)" opacity="0.06"/>' +
    '<line x1="' + cx.toFixed(1) + '" y1="0" x2="' + cx.toFixed(1) + '" y2="' + h + '" stroke="var(--sig-ink)" stroke-width="1"/>' +
    '<line x1="0" y1="' + cy.toFixed(1) + '" x2="' + w + '" y2="' + cy.toFixed(1) + '" stroke="var(--sig-ink)" stroke-width="1"/>' +
    '<path d="' + path + '" fill="none" stroke="var(--sig-cobalt)" stroke-width="2.5"/>' +
    '<rect x="' + (px(last.x) - 4) + '" y="' + (py(last.y) - 4) + '" width="8" height="8" fill="var(--sig-cobalt)"/>' +
    '<text x="8" y="14" font-size="12" fill="var(--sig-ink)" font-family="var(--font-num,monospace)">LEADING</text>' +
    '<text x="' + (w - 78) + '" y="' + (h - 6) + '" font-size="12" fill="var(--sig-ink)" font-family="var(--font-num,monospace)">LAGGING</text>' +
    '<text x="' + (w / 2 - 32) + '" y="' + (h - 6) + '" font-size="12" fill="var(--sig-ink)" font-family="var(--font-num,monospace)">RS-Ratio</text>' +
    '<text transform="translate(11 ' + (h / 2 + 24) + ') rotate(-90)" font-size="12" fill="var(--sig-ink)" font-family="var(--font-num,monospace)">RS-Momentum</text>';
  host.appendChild(svg);
  return host;
}

function tdSection(flag, nodes) {
  const sec = document.createElement("section");
  sec.className = "td-sec";
  const f = document.createElement("div");
  f.className = "td-flag";
  f.textContent = flag;
  sec.appendChild(f);
  const inner = document.createElement("div");
  inner.className = "td-sec-inner";
  (Array.isArray(nodes) ? nodes : [nodes]).forEach((n) => { if (n) inner.appendChild(n); });
  sec.appendChild(inner);
  return sec;
}

function openStockFromTheme(sym) {
  THEME_DRAWER_BACK = THEME_DRAWER_NAME;
  THEME_DRAWER_BACK_GRAIN = THEME_DRAWER_GRAIN;
  closeThemeDrawer({ keepBack: true });
  if (typeof openDrawer === "function") openDrawer(sym);
  const back = document.getElementById("d-theme-back");
  if (back) {
    back.hidden = false;
    back.textContent = "‹ " + (THEME_DRAWER_BACK || "Theme") + " · " + THEME_DRAWER_BACK_GRAIN.replace("_", " ");
    back.onclick = () => {
      const name = THEME_DRAWER_BACK;
      const grain = THEME_DRAWER_BACK_GRAIN;
      THEME_DRAWER_BACK = null;
      THEME_DRAWER_BACK_GRAIN = "sub_industry";
      back.hidden = true;
      if (typeof closeDrawer === "function") closeDrawer();
      if (name) openThemeDrawer(name, grain);
    };
  }
}

function closeThemeDrawer(opts) {
  const d = document.getElementById("theme-drawer");
  if (!d) return;
  d.classList.remove("open", "sig-wipe");
  d.hidden = true;
  if (!(opts && opts.keepBack)) {
    THEME_DRAWER_NAME = null;
    THEME_DRAWER_GRAIN = "sub_industry";
  }
}

function openThemeDrawer(themeName, grain = "sub_industry") {
  const d = document.getElementById("theme-drawer");
  if (!d || !themeName) return;
  const meta = themeMetaByName(themeName, grain);
  if (!meta) return;
  const members = themeMembersFor(themeName, grain);
  const period = (typeof STATE !== "undefined" && STATE.period) ? STATE.period : 1;
  THEME_DRAWER_NAME = themeName;
  THEME_DRAWER_GRAIN = grain;

  // Close stock drawer when opening theme
  try {
    const sd = document.getElementById("drawer");
    if (sd) sd.classList.remove("open");
    const back = document.getElementById("d-theme-back");
    if (back) back.hidden = true;
    THEME_DRAWER_BACK = null;
  } catch (_) {}

  const title = document.getElementById("td-title");
  if (title) {
    const sector = meta.sector || "";
    const ind = meta.ind || "";
    const path = grain === "sub_industry" ? [sector, ind, themeName] : grain === "industry" ? [sector, themeName] : [themeName];
    title.textContent = path.filter(Boolean).join(" › ");
    title.title = path.filter(Boolean).join(" · ") + " · " + grain.replace("_", " ");
  }

  const rankline = document.getElementById("td-rankline");
  if (rankline) {
    rankline.innerHTML = "";
    const rank = grain === "sub_industry" && DATA && DATA.themeRanks ? DATA.themeRanks[themeName] || null : null;
    if (rank) {
      const rb = document.createElement("span");
      rb.className = "td-rank" + (rank === 1 ? " is-top" : "");
      rb.textContent = "#" + rank;
      rankline.appendChild(rb);
    }
    if (meta && meta.stateToken) {
      const st = document.createElement("span");
      st.className = "td-stamp up";
      st.textContent = meta.stateToken;
      st.title = "Legacy ranking state input; provisional, not audited persistence.";
      rankline.appendChild(st);
    }
    if (meta && meta.state) {
      const st = document.createElement("span");
      st.className = "td-stamp" + (meta.state === "LOW_SAMPLE" ? " warn" : " up");
      st.textContent = meta.state;
      rankline.appendChild(st);
    }
    const hero = document.createElement("span");
    hero.className = "td-hero";
    const rel = meta ? relForPeriod(meta) : null;
    const hv = rel ? rel.v : null;
    hero.textContent = (hv === null || hv === undefined || !isFinite(Number(hv))) ? "—" : (fmtSigned(hv, 2) + "pp · " + (rel ? rel.w + "D" : "median"));
    hero.setAttribute("aria-label", (rel ? rel.w + "-session" : "median") + " median-relative return in percentage points");
    hero.classList.add(Number(hv) >= 0 ? "up" : "down");
    rankline.appendChild(hero);
  }

  const metaEl = document.getElementById("td-meta");
  if (metaEl) {
    const n = members.length;
    const to = meta && meta.turnoverCr != null ? ("₹" + Number(meta.turnoverCr).toFixed(0) + " Cr") : "—";
    const rv = meta && meta.themeRvol != null ? (Number(meta.themeRvol).toFixed(1) + "×") : "—";
    const sess = (DATA && DATA.session) ? DATA.session : "—";
    const scope = grain === "sub_industry" ? "sub-industry" : grain;
    metaEl.textContent = n + " visible " + scope + " members · " + to + " · all-" + scope + " rVol " + rv + " · data " + sess + " · window " + (PERIOD_LABEL[period] || period);
  }

  const lowSample = !!(meta && (meta.state === "LOW_SAMPLE" || (meta.count != null && meta.count < 5))) || members.length < 5;
  const warn = document.getElementById("td-warn");
  if (warn) {
    if (lowSample) {
      warn.hidden = false;
      warn.textContent = "Only " + members.length + " names — read with care";
    } else {
      warn.hidden = true;
      warn.textContent = "";
    }
  }

  const body = document.getElementById("td-body");
  if (body) {
    body.innerHTML = "";
    // MONEY uses full-theme builder aggregates, not card-filtered members.
    body.appendChild(tdSection("MONEY", paintTdMoney(meta)));
    // STRENGTH
    const strengthNodes = [paintTdStrengthStrip(meta), paintTdRankLine(meta)];
    const rrg = paintTdRrg(meta);
    if (rrg) strengthNodes.push(rrg);
    body.appendChild(tdSection("STRENGTH", strengthNodes));
    body.appendChild(tdSection("POSITION MAP & MEMBERS", paintThemeAnalytics(members, themeName, grain)));
    body.appendChild(tdSection("WINDOW RANKS", paintThemeWindowBump(
      themeArrayForGrain(grain), grain, themeName, false)));
    body.appendChild(tdSection("RANK HISTORY", paintTdRankHistory(meta, grain)));

    // PARTICIPATION
    const partNodes = [];
    if (!lowSample) {
      partNodes.push(paintTdAdvDec(members, period));
      partNodes.push(paintTdWaffles(members, false));
      partNodes.push(paintTdDotStrip(members, period));
    } else {
      partNodes.push(paintTdWaffles(members, true));
      const na = document.createElement("div");
      na.className = "muted";
      na.style.fontSize = "11px";
      na.style.fontFamily = "var(--font-num, monospace)";
      na.textContent = "participation % and dot strip n/a (fewer than 5 names)";
      partNodes.push(na);
    }
    body.appendChild(tdSection("PARTICIPATION", partNodes));

    // STRUCTURE
    const structNodes = [paintTdSetupStack(members), paintTdSlope(members, period)];
    body.appendChild(tdSection("STRUCTURE", structNodes));

    // These preview panels have no measured backing in DATA: name that absence,
    // keep real queued-study status, and never paint illustrative values.
    const timing = document.createElement("div");
    timing.className = "td-data-status-list";
    const timingRows = [
      ["Lifecycle state age", "Unavailable", "This payload carries the current state label, not a dated state-age series."],
      ["Seasonality · row 83", "Queued · not run", "No seasonality result is published in this payload."],
      ["Risk-adjusted momentum · row 84", "Queued · not run", "No study result is published in this payload; existing edge rows remain provisional / NOTSAFE."]
    ];
    timingRows.forEach(([label, status, detail]) => {
      const row = document.createElement("div");
      row.className = "td-data-status-row";
      const heading = document.createElement("div");
      heading.className = "td-data-status-heading";
      const name = document.createElement("span");
      name.textContent = label;
      const state = document.createElement("b");
      state.textContent = status;
      heading.append(name, state);
      const note = document.createElement("small");
      note.textContent = detail;
      row.append(heading, note);
      timing.appendChild(row);
    });
    body.appendChild(tdSection("TIMING", timing));

    const checklist = document.createElement("div");
    checklist.className = "td-data-status-row";
    const checklistHeading = document.createElement("div");
    checklistHeading.className = "td-data-status-heading";
    const checklistName = document.createElement("span");
    checklistName.textContent = "PIN-15-002 checklist";
    const checklistState = document.createElement("b");
    checklistState.textContent = "Not evaluated";
    checklistHeading.append(checklistName, checklistState);
    const checklistNote = document.createElement("small");
    checklistNote.textContent = "Checklist inputs and verdict are not included in this payload; no preview-only checks are shown as results.";
    checklist.append(checklistHeading, checklistNote);
    body.appendChild(tdSection("CHECKLIST", checklist));

    // Stagger delays
    const reduced = themeDrawerReducedMotion();
    [...body.querySelectorAll(".td-sec")].forEach((sec, i) => {
      sec.style.setProperty("--td-delay", (i * 40) + "ms");
      if (reduced) sec.classList.add("no-motion");
    });
  }

  // S-68: the theme drawer's inline Explain disclosure — the SAME assistant service
  // every other surface uses; reset to idle for the opened theme (never auto-opens).
  // Optional by construction: a missing module leaves the drawer exactly as it was.
  try {
    if (window.SATMapsAssistant && typeof window.SATMapsAssistant.renderFor === "function") {
      window.SATMapsAssistant.renderFor("theme", { theme: themeName, grain: grain,
        session: (typeof DATA !== "undefined" && DATA && DATA.session) ? DATA.session : null });
    }
  } catch (_) { /* the explain disclosure is never fatal */ }

  d.hidden = false;
  // force reflow then open with wipe
  void d.offsetWidth;
  d.classList.add("open");
  if (!themeDrawerReducedMotion()) d.classList.add("sig-wipe");
  else d.classList.add("no-motion");
  setTimeout(() => {
    const c = document.getElementById("theme-drawer-close");
    if (c) c.focus();
  }, 50);
}

function wireThemeDrawerChrome() {
  const closeBtn = document.getElementById("theme-drawer-close");
  if (closeBtn) closeBtn.addEventListener("click", () => closeThemeDrawer());
  window.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const sd = document.getElementById("drawer");
    const td = document.getElementById("theme-drawer");
    if (sd && sd.classList.contains("open")) return; // stock drawer handler owns Esc
    if (td && !td.hidden && td.classList.contains("open")) {
      e.stopPropagation();
      closeThemeDrawer();
    }
  }, true);
}

if (typeof window !== "undefined") {
  window.openThemeDrawer = openThemeDrawer;
  window.closeThemeDrawer = closeThemeDrawer;
}
try { wireThemeDrawerChrome(); } catch (_) {}


// ── V1 Phase 7 (§7.1): the drawer's shared-element entrance ─────────────────
// The overlay flies from the clicked thing — a radar card, a heatmap tile, a flow
// particle — into the drawer's own rect, and close runs the reverse into the SAME
// stored origin rect (motion.js keeps it). The morph owns the drawer's entrance
// while it runs (mp-no-slide kills the CSS slide underneath, so the measured
// target rect is already final). Under reduced motion motion.js returns an instant
// handle: the drawer simply opens, with zero animation frames.
let DRAWER_MORPH = null;

function openDrawerMorph(origin, sym) {
  const drawer = document.getElementById("drawer");
  const M = (typeof window !== "undefined") ? window.SatMapsMotion : null;
  const known = allActiveRows().find((x) => x.s === sym) ||
    (DATA.etfRows ? DATA.etfRows.find((x) => x.s === sym) : null);
  if (!drawer || !known || !M || typeof M.morph !== "function") { openDrawer(sym); return null; }
  DRAWER_MORPH = null;   // the previous transition is finished or superseded
  const h = M.morph(origin, drawer, {
    kind: "card-drawer",
    prepare: () => { drawer.classList.add("mp-no-slide"); openDrawer(sym); },
    onDone: () => { drawer.classList.remove("mp-no-slide"); }
  });
  DRAWER_MORPH = h;
  return h;
}
// the same entrance for callers that carry only a symbol and a page rect
// (ui/js/heatmap.js: a tile; ui/js/breadth_flow.js: a particle)
function openDrawerFromRect(rect, sym) {
  if (rect) { openDrawerMorph(rect, sym); return; }
  openDrawer(sym);
}

// §7.1: the mini-chart grows into the full chart. The origin is the card's own
// mini canvas; the target is the workspace's chart container, measured AFTER the
// dialog is open (prepare). The candles are never re-synthesised — both surfaces
// draw the same getStockCandles(row) bars, so only the frame animates.
function openChartFromMini(cardEl, sym) {
  const M = (typeof window !== "undefined") ? window.SatMapsMotion : null;
  let cv = null;
  try { cv = cardEl ? cardEl.querySelector("canvas.rc-candles-cv") : null; } catch (e) { cv = null; }
  if (!M || typeof M.morph !== "function" || !cv) { openChartWorkspace(sym); return null; }
  return M.morph(cv, null, {
    kind: "mini-chart",
    prepare: () => { openChartWorkspace(sym); },
    // the workspace is a modal <dialog> (top layer): the overlay must be hosted
    // inside it, or it would fly underneath the very thing it is growing into
    host: () => document.getElementById("chart-workspace"),
    target: () => document.getElementById("cw-tv-container") || document.getElementById("chart-workspace")
  });
}

// V1 Phase 6 (§6.2/§6.3): the old collapsible breadth panel — its DOM
// (#breadthpanel / #btiles / #mbi-line), its renderer and its help table — is
// GONE. Breadth is a first-class screen now: ui/js/breadth_command.js draws the
// heartbeat, gauge, river, ridgeline, NH−NL, thrust lamps, ratios and XP dial
// (and carries the per-metric help as tooltips), and the XP/MBI figures the old
// strip printed live on that screen's XP row.

// Screen 3: RRG (Relative Rotation Graph) with fading tails and quadrant table
function validRrgPoint(point) {
  return !!point && typeof point.x === "number" && Number.isFinite(point.x) &&
    typeof point.y === "number" && Number.isFinite(point.y);
}

function validRrgSectors(rrg) {
  if (!rrg || !Array.isArray(rrg.sectors)) return [];
  return rrg.sectors
    .filter((sector) => sector && typeof sector.sector === "string" && Array.isArray(sector.tail) && validRrgPoint(sector))
    .map((sector) => ({ ...sector, tail: sector.tail.filter(validRrgPoint) }));
}

let RRG_TAIL_PLAY_RAF = null;
const RRG_TAIL_PLAY_MS = 1200;
let RRG_SELECTED_SECTOR = null;

function playRrgTail() {
  const button = document.getElementById("btn-rrg-play");
  const status = document.getElementById("rrg-play-status");
  const rrg = DATA && DATA.rrg;
  const tails = validRrgSectors(rrg).map((sector) => sector.tail.length);
  const availableFrames = tails.length ? Math.max(0, ...tails) : 0;
  const total = availableFrames;
  if (RRG_TAIL_PLAY_RAF !== null) {
    window.cancelAnimationFrame(RRG_TAIL_PLAY_RAF);
    RRG_TAIL_PLAY_RAF = null;
  }
  if (!availableFrames) {
    if (button) { button.disabled = false; button.textContent = "Replay last 10 sessions"; }
    if (status) status.textContent = "No RRG history available";
    return;
  }
  const canvas = document.getElementById("rrg");
  const canvasInViewport = () => {
    if (document.hidden || !canvas || typeof canvas.getBoundingClientRect !== "function") return false;
    const rect = canvas.getBoundingClientRect();
    const width = window.innerWidth || document.documentElement.clientWidth;
    const height = window.innerHeight || document.documentElement.clientHeight;
    return rect.width > 0 && rect.height > 0 && rect.right > 0 && rect.bottom > 0 && rect.left < width && rect.top < height;
  };
  if (!canvasInViewport()) {
    if (button) { button.disabled = false; button.textContent = "Replay last 10 sessions"; }
    if (status) status.textContent = document.hidden
      ? "RRG replay paused while the document is hidden"
      : "RRG chart is outside the viewport; scroll it into view to play";
    return;
  }
  const reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  if (reduced || typeof window.requestAnimationFrame !== "function") {
    drawRrg();
    if (button) { button.disabled = false; button.textContent = "Replay last 10 sessions"; }
    if (status) status.textContent = reduced
      ? `Reduced motion · all ${total} sessions shown`
      : `Animation unavailable · all ${total} sessions shown`;
    return;
  }

  let shown = 1;
  const started = performance.now();
  const restoreStatic = (message) => {
    if (RRG_TAIL_PLAY_RAF !== null) window.cancelAnimationFrame(RRG_TAIL_PLAY_RAF);
    RRG_TAIL_PLAY_RAF = null;
    if (visibilityHandler && document.removeEventListener) {
      document.removeEventListener("visibilitychange", visibilityHandler);
      visibilityHandler = null;
    }
    drawRrg();
    if (button) { button.disabled = false; button.textContent = "Replay last 10 sessions"; }
    if (status) status.textContent = message;
  };
  let visibilityHandler = null;
  if (document.addEventListener) {
    visibilityHandler = () => {
      if (document.hidden) restoreStatic("RRG replay stopped while the document was hidden");
    };
    document.addEventListener("visibilitychange", visibilityHandler);
  }
  if (button) { button.disabled = true; button.textContent = "Playing…"; }
  if (status) status.textContent = `Sector strength replay · ${shown} of ${total} sessions`;
  drawRrg(shown);

  function step(now) {
    if (typeof STATE !== "undefined" && STATE.view !== "rrg") {
      restoreStatic(`Full ${total}-session tail shown`);
      return;
    }
    if (!canvasInViewport()) {
      restoreStatic(document.hidden
        ? "RRG replay stopped while the document was hidden"
        : "RRG replay stopped when the chart left the viewport");
      return;
    }
    const frame = Math.min(total, Math.max(1, Math.ceil(((now - started) / RRG_TAIL_PLAY_MS) * total)));
    if (frame !== shown) {
      shown = frame;
      drawRrg(shown);
      // Three polite milestone announcements, matching the preview's n=3/6/10 frames.
      if (status && (shown === Math.min(3, total) || shown === Math.min(6, total) || shown === total)) {
        status.textContent = `Sector strength replay · ${shown} of ${total} sessions`;
      }
    }
    if (frame < total) {
      RRG_TAIL_PLAY_RAF = window.requestAnimationFrame(step);
      return;
    }
    restoreStatic(`Complete · all ${total} sessions shown`);
    if (button) button.textContent = "Replay last 10 sessions";
  }
  RRG_TAIL_PLAY_RAF = window.requestAnimationFrame(step);
}

function selectRrgSector(name) {
  if (!validRrgSectors(DATA && DATA.rrg).some((sector) => sector.sector === name)) return false;
  RRG_SELECTED_SECTOR = name;
  drawRrg();
  return true;
}

function drawRrg(frameCount) {
  const canvas = document.getElementById("rrg");
  if (!canvas || !DATA || !DATA.rrg) return;
  const sectors = validRrgSectors(DATA.rrg);
  if (RRG_SELECTED_SECTOR && !sectors.some((sector) => sector.sector === RRG_SELECTED_SECTOR)) {
    RRG_SELECTED_SECTOR = null;
  }
  const selectionInk = (getComputedStyle(document.documentElement).getPropertyValue("--sig-blue") ||
    getComputedStyle(document.documentElement).getPropertyValue("--info")).trim();
  const allTails = sectors.map((sector) => sector.tail);
  const dataFrameCount = Math.max(0, ...allTails.map((tail) => tail.length));
  const visibleFrameCount = frameCount === undefined
    ? dataFrameCount
    : Math.min(dataFrameCount, Math.max(1, Math.floor(Number(frameCount) || 1)));
  const revealFrame = frameCount !== undefined;
  const note = document.getElementById("rrgnote");
  if (note) note.textContent = `${sectors.length} sectors · JdK RS-Ratio/RS-Momentum normalised around 100 · ` +
    `benchmark: ${DATA.rrg.benchmark} · ` +
    (dataFrameCount ? `tails show last ${dataFrameCount} available sessions with opacity fading · ` : "No RRG history available · ") +
    (revealFrame ? `showing ${visibleFrameCount} of ${dataFrameCount} sessions · ` : "") +
    `(${DATA.rrg.excludedSymbols || 0} symbols / ${DATA.rrg.excludedSectors || 0} sectors excluded due to history < 126D or < 4 members)`;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", dataFrameCount
    ? `Relative Rotation Graph. RS-Ratio horizontal axis and RS-Momentum vertical axis; both are normalised around 100, where 100 is neutral. Sector paths show the final ${dataFrameCount} available sessions; arrows point to the latest value.`
    : "Relative Rotation Graph has no available sector history.");
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth, cssH = canvas.clientHeight;
  canvas.width = Math.round(cssW * dpr); canvas.height = Math.round(cssH * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);
  const rootStyle = getComputedStyle(document.documentElement);
  const axisInk = (rootStyle.getPropertyValue("--sig-ink") || rootStyle.getPropertyValue("--ink-1")).trim() || "CanvasText";
  const axisPaper = (rootStyle.getPropertyValue("--sig-paper") || rootStyle.getPropertyValue("--surface-1")).trim() || "Canvas";

  const pts = allTails.flat();
  if (!pts.length) {
    ctx.fillStyle = axisInk;
    ctx.font = "12px -apple-system, sans-serif";
    ctx.fillText("No RRG history available", 16, 28);
    return;
  }
  const pad = 48;
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  const quantile = (values, p) => {
    const sorted = [...values].sort((a, b) => a - b);
    return sorted[Math.min(sorted.length - 1, Math.max(0, Math.floor(p * (sorted.length - 1))))];
  };
  const spanX = Math.max(2.8, quantile(xs.map((v) => Math.abs(v - 100)), 0.9) * 1.35);
  const spanY = Math.max(2.8, quantile(ys.map((v) => Math.abs(v - 100)), 0.9) * 1.35);
  const x0 = 100 - spanX, x1 = 100 + spanX, y0 = 100 - spanY, y1 = 100 + spanY;
  const px = (v) => pad + ((v - x0) / (x1 - x0)) * (cssW - pad * 2);
  const py = (v) => cssH - pad - ((v - y0) / (y1 - y0)) * (cssH - pad * 2);

  // Quadrants
  const nightEdition = document.documentElement.dataset.edition === "night";
  const q = [
    [px(100), py(y1), px(x1) - px(100), py(100) - py(y1), nightEdition ? "rgba(46,229,157,0.10)" : "rgba(16,185,129,0.08)", "LEADING"],
    [px(x0), py(y1), px(100) - px(x0), py(100) - py(y1), nightEdition ? "rgba(255,176,32,0.10)" : "rgba(245,158,11,0.08)", "IMPROVING"],
    [px(x0), py(100), px(100) - px(x0), py(y0) - py(100), nightEdition ? "rgba(255,64,88,0.10)" : "rgba(239,68,68,0.08)", "LAGGING"],
    [px(100), py(100), px(x1) - px(100), py(y0) - py(100), nightEdition ? "rgba(255,176,32,0.07)" : "rgba(251,146,60,0.08)", "WEAKENING"],
  ];
  ctx.font = "11px -apple-system, sans-serif";
  for (const [x, y, w, h, fill, label] of q) {
    ctx.fillStyle = fill; ctx.fillRect(x, y, w, h);
    ctx.fillStyle = axisInk; ctx.fillText(label, x + 8, y + 16);
  }
  ctx.strokeStyle = nightEdition ? "rgba(244,241,234,0.48)" : "rgba(18,18,18,0.42)";
  ctx.beginPath(); ctx.moveTo(px(100), pad); ctx.lineTo(px(100), cssH - pad); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(pad, py(100)); ctx.lineTo(cssW - pad, py(100)); ctx.stroke();
  // Keep the axis captions in the reserved top margin, above the plotted tails.
  ctx.font = "700 12px -apple-system, sans-serif";
  const axisLabel = (text, x, baseline, align) => {
    const tw = ctx.measureText(text).width;
    const left = Math.max(2, Math.min(cssW - tw - 8, align === "right" ? x - tw : x));
    ctx.fillStyle = axisPaper;
    ctx.fillRect(left - 3, baseline - 12, tw + 6, 16);
    ctx.strokeStyle = axisInk;
    ctx.lineWidth = 0.75;
    ctx.strokeRect(left - 3, baseline - 12, tw + 6, 16);
    ctx.fillStyle = axisInk;
    ctx.fillText(text, left, baseline);
  };
  const axisCaptionY = pad - 8;
  const narrowRrg = cssW < 560;
  axisLabel(narrowRrg ? "RS-Momentum ↑" : "RS-Momentum ↑ · index 100 = neutral", pad + 4, axisCaptionY, "left");
  axisLabel(narrowRrg ? "RS-Ratio →" : "RS-Ratio → · index 100 = neutral", cssW - pad - 4, axisCaptionY, "right");

  const placed = [];
  const tbody = document.querySelector("#rrgtable tbody");
  tbody.innerHTML = "";
  // G25: sector colour legend (HTML, accessible; canvas text is not)
  const legend = document.getElementById("rrg-legend");
  if (legend) {
    legend.innerHTML = sectors
      .map((sec) => `<span class="rrg-legend-item"><i class="rrg-legend-swatch" style="background:${sectorColour(sec.sector)}"></i>${sec.sector}</span>`)
      .join("");
  }

  for (const s of sectors) {
    const selected = s.sector === RRG_SELECTED_SECTOR;
    const colour = selected && selectionInk ? selectionInk : sectorColour(s.sector);
    // Reveal backward from the current endpoint so the plotted dot, quadrant,
    // table values and sector identity remain the current published observation.
    const sourceTail = s.tail;
    const tail = revealFrame ? sourceTail.slice(-visibleFrameCount) : sourceTail;
    const n = tail.length;
    if (!n) continue;
    // Fading tail segments
    for (let i = 1; i < n; i++) {
      const p1 = tail[i - 1], p2 = tail[i];
      const alpha = 0.35 + 0.65 * (i / (n - 1));
      ctx.strokeStyle = colour;
      ctx.lineWidth = 2;
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.moveTo(px(p1.x), py(p1.y));
      ctx.lineTo(px(p2.x), py(p2.y));
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    const last = tail[tail.length - 1];
    const cx = px(last.x), cy = py(last.y);
    if (n > 1) {
      const prev = tail[n - 2];
      const ax = cx - px(prev.x), ay = cy - py(prev.y);
      const al = Math.hypot(ax, ay);
      if (al > 0.001) {
        const ux = ax / al, uy = ay / al, tipX = cx + ux * 7, tipY = cy + uy * 7, back = 8, wing = 3.5;
        ctx.beginPath();
        ctx.moveTo(tipX, tipY);
        ctx.lineTo(tipX - ux * back - uy * wing, tipY - uy * back + ux * wing);
        ctx.lineTo(tipX - ux * back + uy * wing, tipY - uy * back - ux * wing);
        ctx.closePath();
        ctx.fillStyle = colour;
        ctx.strokeStyle = axisPaper;
        ctx.lineWidth = 1;
        ctx.fill();
        ctx.stroke();
      }
    }
    ctx.beginPath(); ctx.arc(cx, cy, 5.5, 0, Math.PI * 2);
    ctx.fillStyle = colour; ctx.fill();
    ctx.strokeStyle = axisPaper; ctx.lineWidth = 1.25; ctx.stroke();

    const label = s.sector.length > 24 ? s.sector.slice(0, 23) + "…" : s.sector;
    ctx.font = "11px -apple-system, sans-serif";
    const w = ctx.measureText(label).width;
    let lx = cx + 8, ly = cy + 3;
    let labelPlaced = false;
    for (const cand of [[cx + 8, cy + 3], [cx + 8, cy - 8], [cx - w - 8, cy + 3], [cx - w - 8, cy - 8], [cx + 8, cy + 16], [cx + 8, cy - 21], [cx - w - 8, cy + 16], [cx - w - 8, cy - 21]]) { // W15-F3: more escape slots
      const left = Math.max(4, Math.min(cssW - w - 4, cand[0]));
      const baseline = Math.max(14, Math.min(cssH - 4, cand[1]));
      const rect = { x: left - 2, y: baseline - 10, w: w + 4, h: 13 };
      const clash = placed.some((p) => rect.x < p.x + p.w + 3 && rect.x + rect.w > p.x - 3 &&
        rect.y < p.y + p.h + 3 && rect.y + rect.h > p.y - 3);
      if (!clash) { lx = left; ly = baseline; placed.push(rect); labelPlaced = true; break; }
    }
    if (!labelPlaced) placed.push({ x: lx - 2, y: ly - 10, w: w + 4, h: 13 });
    ctx.fillStyle = axisPaper;
    ctx.fillRect(lx - 2, ly - 10, w + 4, 13);
    ctx.strokeStyle = axisInk;
    ctx.lineWidth = 0.5;
    ctx.strokeRect(lx - 2, ly - 10, w + 4, 13);
    ctx.fillStyle = axisInk;
    ctx.fillText(label, lx, ly);

    // Populate adjacent table
    const tr = document.createElement("tr");
    const safeSector = String(s.sector).replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[ch]);
    tr.innerHTML = `<td><button type="button" class="rrg-sector-select" data-rrg-sector="${safeSector}" aria-pressed="${selected ? "true" : "false"}">${safeSector}</button></td>` +
      `<td><span class="regimebadge regime-${s.quadrant === "LEADING" ? "BULL" : (s.quadrant === "LAGGING" ? "BEAR" : "CHOP")}">${s.quadrant}</span></td>` +
      `<td>${s.x.toFixed(1)}</td><td>${s.y.toFixed(1)}</td>` +
      `<td>${s.angle !== undefined ? s.angle + "°" : "—"}</td><td>${s.members}</td>`;
    tbody.appendChild(tr);
  }
}

// Screen 2: 4-Quadrant Strategic Momentum Leadership Scatter
function drawBubbles() {
  const canvas = document.getElementById("bubbles");
  if (!canvas) return;
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth, cssH = canvas.clientHeight;
  canvas.width = Math.round(cssW * dpr);
  canvas.height = Math.round(cssH * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const rows = filteredRows().filter((r) => r.rs63 !== null && r.accel5 !== null);
  const pad = 54;
  const plotW = cssW - pad * 2, plotH = cssH - pad * 2;

  if (rows.length === 0) {
    ctx.fillStyle = "#7d8b9c"; ctx.font = "12px sans-serif";
    ctx.fillText("No stocks with 63-session history match filters", pad, pad + 20);
    BUBBLES = [];
    return;
  }

  // Clamped X (RS63 pp) and Y (5D Accel)
  const xs = rows.map((r) => r.rs63), ys = rows.map((r) => r.accel5);
  const spanX = Math.max(15, Math.min(80, Math.max(...xs.map(Math.abs))));
  const spanY = Math.max(8, Math.min(40, Math.max(...ys.map(Math.abs))));

  const px = (x) => pad + ((x + spanX) / (spanX * 2)) * plotW;
  const py = (y) => cssH - pad - ((y + spanY) / (spanY * 2)) * plotH;

  // 4 Quadrants Background
  ctx.fillStyle = "rgba(16,185,129,0.05)"; ctx.fillRect(px(0), py(spanY), px(spanX) - px(0), py(0) - py(spanY)); // Leading
  ctx.fillStyle = "rgba(245,158,11,0.05)"; ctx.fillRect(px(-spanX), py(spanY), px(0) - px(-spanX), py(0) - py(spanY)); // Emerging Reversals
  ctx.fillStyle = "rgba(251,146,60,0.05)"; ctx.fillRect(px(0), py(0), px(spanX) - px(0), py(-spanY) - py(0)); // Weakening
  ctx.fillStyle = "rgba(239,68,68,0.05)"; ctx.fillRect(px(-spanX), py(0), px(0) - px(-spanX), py(-spanY) - py(0)); // Laggards

  // Quadrant Watermarks
  ctx.font = "700 11px -apple-system, sans-serif";
  ctx.fillStyle = "rgba(16,185,129,0.25)"; ctx.fillText("LEADING MOMENTUM (High RS + Accel)", px(spanX) - 230, py(spanY) + 20);
  ctx.fillStyle = "rgba(245,158,11,0.25)"; ctx.fillText("EMERGING REVERSALS (Early Flow)", px(-spanX) + 12, py(spanY) + 20);
  ctx.fillStyle = "rgba(251,146,60,0.25)"; ctx.fillText("WEAKENING / EXTENDED LEADERS", px(spanX) - 200, py(-spanY) - 12);
  ctx.fillStyle = "rgba(239,68,68,0.25)"; ctx.fillText("LAGGARDS (underperforming)", px(-spanX) + 12, py(-spanY) - 12);

  // Zero axes
  ctx.strokeStyle = "#2b3d52"; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(px(0), pad); ctx.lineTo(px(0), cssH - pad); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(pad, py(0)); ctx.lineTo(cssW - pad, py(0)); ctx.stroke();

  ctx.fillStyle = "#94a3b8"; ctx.font = "10px sans-serif";
  ctx.fillText("← Lagging Market | 3-Month RS Excess vs Market (pp) | Leading Market →", cssW / 2 - 160, cssH - pad + 24);
  ctx.save(); ctx.translate(14, cssH / 2 + 70); ctx.rotate(-Math.PI / 2);
  ctx.fillText("← Decelerating | 5-Day RS Acceleration (pp) | Accelerating →", 0, 0); ctx.restore();

  // Draw points (W15 fast-follow: largest first — small bubbles stay visible in dense centers)
  const drawOrder = [...rows].sort((a, b) =>
    Math.sqrt(Math.max(0.2, b.adtvCr || 0.5)) - Math.sqrt(Math.max(0.2, a.adtvCr || 0.5)));
  BUBBLES = [];
  for (const r of drawOrder) {
    const cx = px(Math.max(-spanX, Math.min(spanX, r.rs63)));
    const cy = py(Math.max(-spanY, Math.min(spanY, r.accel5)));
    const radius = Math.max(3, Math.min(18, Math.sqrt(Math.max(0.2, r.adtvCr || 0.5)) * 2.4));
    const colour = sectorColour(r.sector || "(no sector)");

    ctx.beginPath(); ctx.arc(cx, cy, radius, 0, Math.PI * 2);
    ctx.fillStyle = colour; ctx.globalAlpha = 0.5; ctx.fill(); // W15 fast-follow: less overdraw sludge
    ctx.strokeStyle = r.reactor >= 1.8 ? "#f59e0b" : "rgba(255,255,255,0.55)";
    ctx.lineWidth = r.reactor >= 1.8 ? 2 : 0.8;
    ctx.stroke();

    BUBBLES.push({ x: cx, y: cy, r: radius, row: r, v: r.rs63, sector: r.sector });
  }
  ctx.globalAlpha = 1;

  // Label top institutional momentum names (W15 fast-follow: collision-aware placement)
  const topNames = [...rows].sort((a, b) => ((b.rs63 + b.accel5) * (b.adtvCr || 1)) - ((a.rs63 + a.accel5) * (a.adtvCr || 1))).slice(0, 18);
  ctx.font = "700 9.5px -apple-system, sans-serif";
  const placedLabels = [];
  let placedCount = 0;
  for (const r of topNames) {
    if (placedCount >= 12) break;
    const b = BUBBLES.find((pt) => pt.row.s === r.s);
    if (!b) continue;
    const label = r.s;
    const w = ctx.measureText(label).width;
    let spot = null;
    for (const [lx0, ly0] of [[b.x + b.r + 2, b.y - 7], [b.x + b.r + 2, b.y + 5], [b.x - b.r - w - 4, b.y - 7], [b.x - b.r - w - 4, b.y + 5], [b.x + b.r + 2, b.y - 20], [b.x + b.r + 2, b.y + 16]]) {
      const clash = placedLabels.some((q) => Math.abs(q[0] - lx0) < w + 6 && Math.abs(q[1] - ly0) < 12);
      if (!clash) { spot = [lx0, ly0]; break; }
    }
    if (!spot) continue; // dense center: skip the label rather than stack it
    placedLabels.push(spot);
    placedCount++;
    ctx.fillStyle = "rgba(8,12,16,0.85)";
    ctx.fillRect(spot[0], spot[1], w + 4, 11);
    ctx.fillStyle = "#fff";
    ctx.fillText(label, spot[0] + 2, spot[1] + 9);
  }
}

// G24: RRG small multiples — one auto-scaled panel per sector, toggle-gated
function drawRrgMultiples() {
  const wrap = document.getElementById("rrg-multiples");
  if (!wrap || !DATA.rrg) return;
  wrap.innerHTML = "";
  const rootStyle = getComputedStyle(document.documentElement);
  const endpointInk = (rootStyle.getPropertyValue("--sig-ink") || rootStyle.getPropertyValue("--ink-1")).trim() || "CanvasText";
  for (const s of validRrgSectors(DATA.rrg)) {
    const panel = document.createElement("div");
    panel.className = "rrg-mini";
    const cv = document.createElement("canvas");
    cv.width = 220; cv.height = 150;
    panel.appendChild(cv);
    const cap = document.createElement("div");
    cap.className = "rrg-mini-cap";
    cap.textContent = `${s.sector} · ${s.quadrant || ""}`;
    panel.appendChild(cap);
    wrap.appendChild(panel);
    const ctx = cv.getContext("2d");
    ctx.clearRect(0, 0, cv.width, cv.height);
    const tail = s.tail || [];
    if (tail.length < 2) continue;
    const xs = tail.map((p) => p.x), ys = tail.map((p) => p.y);
    const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
    const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
    const span = Math.max(1.5, Math.max(Math.max(...xs.map((v) => Math.abs(v - cx))), Math.max(...ys.map((v) => Math.abs(v - cy)))) * 1.4);
    const px = (x) => 12 + ((x - (cx - span)) / (2 * span)) * (cv.width - 24);
    const py = (y) => cv.height - 12 - ((y - (cy - span)) / (2 * span)) * (cv.height - 24);
    // quadrant crosslines relative to the sector's own center (100 is global; draw if in range)
    ctx.strokeStyle = "#253346"; ctx.lineWidth = 1;
    const colour = sectorColour(s.sector);
    for (let i = 1; i < tail.length; i++) {
      const age = (i / (tail.length - 1));
      ctx.globalAlpha = 0.15 + 0.85 * age;
      ctx.strokeStyle = colour;
      ctx.beginPath();
      ctx.moveTo(px(tail[i - 1].x), py(tail[i - 1].y));
      ctx.lineTo(px(tail[i].x), py(tail[i].y));
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    const last = tail[tail.length - 1];
    ctx.beginPath(); ctx.arc(px(last.x), py(last.y), 4, 0, Math.PI * 2);
    ctx.fillStyle = colour; ctx.fill();
    ctx.font = "700 11px -apple-system, sans-serif";
    ctx.fillStyle = endpointInk;
    ctx.fillText(`${s.x.toFixed(0)} / ${s.y.toFixed(0)}`, px(last.x) + 6, py(last.y) - 4);
  }
}

// Screen 1: Cards View with Thematic HUD and Dynamic Auto-Sorting

/* ── §6.2 stock-chip 5-session persistence strip (owner 2026-09-28) ──────────
   Source: getStockCandles last 6 closes → 5 close-to-close returns, oldest left
   → today right. Skeleton (hatched) until the candle store is ready, then one
   guarded repaint from initCandleStore. Tooltip lists the 5 dates + % each.
   Neutral paper for |r| < 0.25%; up/down ramp intensity buckets otherwise;
   hatched for a missing session. Visual only — no ranking / plan maths. */
function chipPersistColour(ret) {
  if (ret === null || ret === undefined || !isFinite(ret)) return null;
  if (Math.abs(ret) < 0.25) return null; // caller paints .flat (paper)
  return colourReturn(ret);
}
function chipPersistCells(r) {
  // Returns { ready, cells:[{miss,ret,date,bg}], title }.
  // Candle shape from CANDLE_STORE: [o, h, l, c, v, dStr].
  let candles = [];
  try { candles = (typeof getStockCandles === "function") ? getStockCandles(r) : []; } catch (_) { candles = []; }
  if (!candles || candles.length < 2) {
    return {
      ready: false,
      cells: [0, 1, 2, 3, 4].map(() => ({ miss: true, ret: null, date: "", bg: null })),
      title: "5-session persistence — candles loading…"
    };
  }
  const tail = candles.slice(-6);
  const cells = [];
  const tip = [];
  // Need 6 closes for 5 returns; if fewer than 6, left-pad with misses.
  const nRet = Math.max(0, tail.length - 1);
  const missPad = Math.max(0, 5 - nRet);
  for (let k = 0; k < missPad; k++) {
    cells.push({ miss: true, ret: null, date: "", bg: null });
    tip.push("— · missing session");
  }
  for (let i = 1; i < tail.length && cells.length < 5; i++) {
    const prev = tail[i - 1], cur = tail[i];
    const c0 = prev && isFinite(Number(prev[3])) ? Number(prev[3]) : null;
    const c1 = cur && isFinite(Number(cur[3])) ? Number(cur[3]) : null;
    const dStr = (cur && cur[5]) ? String(cur[5]) : "";
    if (c0 === null || c1 === null || !(c0 > 0)) {
      cells.push({ miss: true, ret: null, date: dStr, bg: null });
      tip.push((dStr || "—") + " · missing session");
      continue;
    }
    const ret = ((c1 - c0) / c0) * 100;
    const bg = chipPersistColour(ret);
    cells.push({ miss: false, ret: ret, date: dStr, bg: bg });
    const sign = ret > 0 ? "+" : "";
    tip.push((dStr || "—") + " · " + sign + ret.toFixed(2) + "%");
  }
  while (cells.length < 5) {
    cells.push({ miss: true, ret: null, date: "", bg: null });
    tip.push("— · missing session");
  }
  return {
    ready: true,
    cells: cells.slice(0, 5),
    title: tip.join("\n")
  };
}
function paintChipDaysEl(daysEl, r) {
  if (!daysEl || !r) return false;
  const info = chipPersistCells(r);
  const html = info.cells.map((c) => {
    if (c.miss) return '<i class="miss"></i>';
    if (c.bg === null) return '<i class="flat"></i>';
    return '<i style="background:' + c.bg + '"></i>';
  }).join("");
  daysEl.innerHTML = html;
  daysEl.title = info.title;
  daysEl.setAttribute("data-persist", info.ready ? "ready" : "skeleton");
  return info.ready;
}
function fillVisibleChipDays() {
  // ONE guarded pass after CANDLE_STORE decodes — same shape as fillVisibleMiniCandles.
  const nodes = document.querySelectorAll(".chip .chip-days");
  if (!nodes || !nodes.length) return 0;
  const bySym = new Map();
  try {
    for (const row of allActiveRows()) {
      if (row && row.s) bySym.set(row.s, row);
    }
  } catch (_) { return 0; }
  let n = 0;
  for (const el of nodes) {
    const chip = el.closest ? el.closest(".chip") : null;
    const sym = chip && chip.dataset ? chip.dataset.symbol : null;
    const r = sym ? bySym.get(sym) : null;
    if (!r) continue;
    try { if (paintChipDaysEl(el, r)) n++; } catch (_) {}
  }
  return n;
}

function compareCardChipRows(a, b) {
  const mode = STATE.bSortFilter || "winners";
  if (mode === "rvol") return (b.rvol20 || 0) - (a.rvol20 || 0);
  if (mode === "rs") return (b.rs63 || 0) - (a.rs63 || 0);
  const av = valueOf(a, STATE.period), bv = valueOf(b, STATE.period);
  const aMissing = av === null || av === undefined, bMissing = bv === null || bv === undefined;
  if (aMissing || bMissing) return aMissing === bMissing ? 0 : (aMissing ? 1 : -1);
  return mode === "losers" ? av - bv : bv - av;
}

function openCardChip(el, symbol) {
  // TODAY and Explore chips are the same stock-details action in both density modes.
  openDrawerMorph(el, symbol);
}

function chip(r, sub, ind) {
  // A2 (2026-09-23): the `dim` liquidity mode is DELETED — nothing is greyed out.
  const periodVal = valueOf(r, STATE.period);
  const unknown = periodVal === null || periodVal === undefined;

  // Z-Score styling classes from Swing-Level Oscillator
  let zClass = "";
  if (r.z !== null && r.z !== undefined) {
    if (r.z >= 2.0) zClass = " z-ext";
    else if (r.z <= -2.0) zClass = " z-os";
    else if (Math.abs(r.z) <= 0.5) zClass = " z-coil";
  }

  // Focus Mode catalyst check: thrust, setups, strong start, or reactor surge
  const hasCatalyst = !!(r.thrust || (r.setups && r.setups.length) || r.ss || (r.reactor && r.reactor >= 1.8));

  // item 6: a dedicated hook for setup-name rows, separate from the catalyst
  // umbrella (thrust/setups/ss/reactor) — the blue setup marker moves onto this.
  const isSetupRow = !!(r.setups && r.setups.length > 0);
  const el = document.createElement("div");
  el.className = "chip" + (r.ipo ? " ipo" : "") + (hasCatalyst ? " has-catalyst" : "") + (isSetupRow ? " is-setup" : "") + zClass;
  const chipBg = getChipColour(r, periodVal);
  el.style.background = chipBg;
  el.style.color = inkFor(chipBg);
  el.tabIndex = 0; // W15-E6
  el.setAttribute("role", "button");
  el.setAttribute("aria-label", `${r.s} ${r.c == null ? "return unavailable at selected replay session" : `${r.c >= 0 ? "+" : ""}${r.c}% at selected session`} — open stock story`);
  el.dataset.symbol = r.s;

  // Tooltip with comprehensive quantified profile
  const zStr = r.z !== null && r.z !== undefined ? `${r.z >= 0 ? "+" : ""}${r.z.toFixed(1)}σ` : "—";
  const rvolStr = r.rvol20 !== null && r.rvol20 !== undefined ? `${r.rvol20.toFixed(1)}x` : "—";
  const setupsStr = (r.setups && r.setups.length) ? ` · Setups: ${r.setups.join(", ")}` : "";
  const thrustStr = r.thrust ? " · INSTITUTIONAL THRUST" : "";
  el.title = `${r.s} · ₹${r.px ? r.px.toFixed(1) : "—"} (${r.c == null ? "return unavailable at selected replay session" : `${r.c >= 0 ? "+" : ""}${r.c ? r.c.toFixed(1) : 0}%`})\n` +
    `3-month strength: ${r.rs63 >= 0 ? "+" : ""}${r.rs63 !== null && r.rs63 !== undefined ? r.rs63.toFixed(1) : "—"}pp · Swing Z: ${zStr} · volume trend: ${rvolStr}\n` +
    `ADTV: ₹${r.adtvCr ? r.adtvCr.toFixed(1) : "—"}Cr${thrustStr}${setupsStr}`;

  // One badge priority for the default interface; the exact values remain in the title and drawer.
  let badgeHtml = "";
  if (r.thrust || r.pp) badgeHtml = `<span class="badge badge-thrust" title="Thrust or volume pocket pivot">${icon("bolt", 12)}</span>`;
  else if (r.circuit === "UC_RISK") badgeHtml = `<span class="badge badge-uc" title="Upper-circuit risk">!UC</span>`;
  else if (r.tight || (r.rmv !== null && r.rmv !== undefined && r.rmv <= 15.0)) badgeHtml = `<span class="badge badge-coiled" style="background:#10b981; color:#fff;" title="Coiled base (relative volume ${r.rmv == null ? "unavailable" : r.rmv.toFixed(0)})">${icon("dot", 12)}</span>`;
  else if (r.ss) badgeHtml = `<span class="badge badge-ss" title="Strong start">${icon("star", 12)}</span>`;
  else if (r.setups && r.setups.includes("SQUEEZE_FIRE")) badgeHtml = `<span class="badge" style="background:#8b5cf6; color:#fff;" title="Squeeze firing">SQ</span>`;
  else if (r.reactor >= 1.8) badgeHtml = `<span class="badge badge-reactor" title="Reactor score ${r.reactor.toFixed(1)}">${icon("bolt", 12)}</span>`;
  else if (r.rvol20 >= 1.8) badgeHtml = `<span class="badge" title="Relative volume ${r.rvol20.toFixed(1)} times">${r.rvol20.toFixed(1)}x</span>`;

  if (!STATE.showBadges) badgeHtml = "";

  // The hero-map strata / tier content is added AFTER this function sets
  // el.innerHTML (see the tail of this function) — an innerHTML assignment
  // REPLACES every child node, so building the strips earlier silently threw them
  // away. Measured 2026-09-26: 945 chips all carried `has-strata` and ZERO
  // .chip-strip children, because el.innerHTML ran last and wiped them.
  // Therefore this function records the geometry on the element and the sibling
  // call at the very end of buildChip paints it. Never move that call above an
  // innerHTML write.
  // ═══ HERO-MAP DIRECTIONS 1 + 2, ported onto the card tile ═══════════════
  // design/HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md §3 (strata) + §2.2 (tiers).
  // The owner asked for an UPGRADED view of these cards, never a treemap
  // (2026-09-26), so both directions land HERE rather than on the canvas map.
  //
  // splitBands/tierFor are the tested pure functions in the CARDS TILE GEOMETRY
  // block (tools/cards_strata.cjs 15/15, tools/cards_tier.cjs 22/22). This is the
  // call site - until it existed the block was green and unwired, which is the
  // exact "tested but invisible" failure the tier content hit on 2026-09-25.
  //
  // A tile's height is not known until it is laid out, so the tier is read from a
  // CSS custom property the stylesheet sets per density, and the bands are emitted
  // as nested spans whose heights are percentages. Nothing here invents a value:
  // a null RS / ADR / pivot / turnover emits NO element rather than a zero (R3).
  const tileH = chipTileHeight(STATE.density);          // the laid-out chip height
  const tileW = chipTileWidth(STATE.density);
  const sizeTier = tierForCard(tileW, tileH);            // the size ladder (ceiling)
  // MERIT decides the tier the tile actually draws: a Focus Zone name or a
  // liquid, planned name earns the RS ring and the entry-style line even at 30px.
  // Measured 2026-09-26: size alone capped the whole grid at B and the C/D content
  // was unreachable — a green suite and an invisible feature.
  const tier = meritTier(r, sizeTier);
  const tierWhy = meritTier(r, sizeTier, true);
  const bands = splitBands(tileH);
  const splits = bands.length === 3;

  el.classList.add("tier-" + tier);
  el.dataset.tier = tier;
  // The tile's own tooltip says WHY it earned this tier, so a reader never has to
  // guess whether a ring means "in the zone" or "big and liquid".
  el.dataset.tierWhy = tierWhy;
  // The entry-style note moves into the title so it is readable where there is room
  // (the D tile has 30px of height and already carries the ticker, the % and the
  // money line). Appending to `title` keeps the existing quantified profile.
  if (tier === "D" && r.styleNote) {
    el.title = el.title + "\nEntry: " + r.styleNote;
  }


  // P3-87 (orchestrator 2026-09-23): the Part A lane removed the `.dimmed` concept
  // (no element may use opacity<1 as a status signal) but this tile still referenced
  // the deleted `isDimmed` — a ReferenceError under reduced motion (found by the TGT
  // probe lane). The thin marker is now its own explicit condition: exactly the one
  // its own title states.
  const thinNow = (typeof r.adtvCr === "number" && isFinite(r.adtvCr)
    && typeof STATE.minAdtv === "number" && STATE.minAdtv > 0 && r.adtvCr < STATE.minAdtv);
  const thinTag = thinNow ? `<span class="thin-tag" title="thin liquidity (ADTV < floor) — ADTV ₹${fmtAdtv(r.adtvCr)}Cr < ₹${STATE.minAdtv}Cr">&middot;</span>` : "";

  /* ── Chip glyphs redesign (owner 2026-09-28, spec §6.2 "Stock chip redesign") ──
     Max TWO small text glyphs, top-right of the chip, 11px mono, no boxes/borders
     (the old boxed "RESULTS −NS" / "IPO" tags rendered as full-width rows and are
     gone). Both routes read fields the payload already carries; nothing recalculated
     and nothing guessed — an unresolvable age means no glyph, per R3.

     E (blue) — row.epEvent.filingSession age computed against DATA.sessionDates,
     same method the old RESULTS badge used; shown only when that age resolves to
     <=10 sessions (spec-provisional N=10). The title keeps the full detailed text,
     including the stale-feed note, even though the on-chip glyph is now one letter.

     IPO (blue) — row.ipo plus row.listed (an ISO calendar date, not a session index).
     Session age is estimated by counting DATA.sessionDates on/after r.listed; if
     r.listed predates the visible session window we cannot confirm recency and — per
     "if unknown ... else nothing" — no glyph is shown rather than guessing one.

     EP (blue on ink fill) — the one filled glyph, shown when this row carries an
     EP-family setup. The membership test is the same one this file already uses for
     the Explore → Setups EP tab (see the eps filter further down), deliberately not a
     second hardcoded list, so the chip can never disagree with that screen about what
     counts as EP. r.setups is the only EP field the payload actually ships; planFamily
     lives on DATA.rows.cols, NOT on the app's row objects, so it is consulted
     defensively and never relied on.

     "EP·E" — an EP that coincides with a results filing <= 10 sessions old.
     Verified against this payload with tools/sb_glyph_expected.py: 19 rows are
     EP, and 14 of them pair with a recent filing, so EP·E is live now, not
     theoretical. The two age fields the payload ships agree exactly — over all
     1,944 epEvent rows, epEvent.sessionsSince equals the age derived from
     filingSession against DATA.sessionDates with delta 0 everywhere — so the
     E route and the EP·E pairing cannot disagree about how old a filing is.
     (An earlier draft of this comment claimed no row could satisfy EP·E
     because it read a field-presence count as a value distribution. The
     reconciliation tool exists so that mistake is caught by measurement.)

     ■ (blue) — any OTHER setup: r.setups is non-empty and the row is not EP.
     Measured on this payload: 1,109 of 2,576 rows (43.1%) carry at least one setup,
     so this is a broad marker by construction. It is implemented as specified; see
     the wave report for the density observation and the ranked filter that already
     exists on the Map for narrowing it.

     PRIORITY (§6.3): EP > IPO > E > ■, never more than two glyphs. EP and IPO and E
     are mutually exclusive by rank; the one permitted pair is EP + E, which is the
     EP·E case and is why E is appended to an existing EP rather than replacing it. */
  let eGlyph = "", ipoGlyph = "", epGlyph = "", setupGlyph = "";

  /* EP family, computed FIRST so the E route below can honour the EP·E rule.
     Same membership test as this file's Explore → Setups EP tab: an explicit
     epCatalyst flag, a singular r.setup of "EP", or a setups entry in the EP
     vocabulary. r.setup / r.planFamily are not part of the row objects this
     payload ships, so each is read defensively — a missing field must never
     throw and must never be treated as a match. */
  const isEpRow = (() => {
    try {
      if (r.epCatalyst === true) return true;
      if (r.setup === "EP") return true;
      const st = Array.isArray(r.setups) ? r.setups : null;
      if (!st || !st.length) return false;
      return st.some((f) => {
        const x = String(f || "").toUpperCase();
        return x === "EP" || x.indexOf("EP_") === 0 || x === "DAY1_EP" || x === "DELAYED_EP";
      });
    } catch (_) { return false; }
  })();

  try {
    const ev = (r.epEvent && typeof r.epEvent === "object") ? r.epEvent : null;
    const filing = ev && ev.filingSession ? String(ev.filingSession) : null;
    if (filing) {
      const sd = (typeof DATA !== "undefined" && DATA && Array.isArray(DATA.sessionDates)) ? DATA.sessionDates : [];
      const at = sd.indexOf(filing);
      const latest = sd.length ? sd[sd.length - 1] : null;
      const ageSessions = (at >= 0 && latest) ? (sd.length - 1 - at) : null;
      const q = ev.quality ? ` · feed quality ${ev.quality}` : "";
      const stale = (ageSessions === null || ageSessions > 3)
        ? " · NOTE: the earnings feed's latest filing is older than the session; a results day inside that gap has no event row"
        : "";
      const t = `Results filed ${filing}${q}${stale}`;
      // §6.3: "E" is shown for a results filing <= 10 sessions old, OR as the
      // second half of the EP·E pair when an EP coincides with results inside
      // that same window. Without the second clause an EP row would lose its E.
      if (ageSessions !== null && (ageSessions <= 10 || isEpRow)) {
        eGlyph = `<span class="chip-glyph chip-glyph-e" title="${t}">E</span>`;
      }
    }
  } catch (_) { eGlyph = ""; }
  try {
    if (r.ipo && r.listed) {
      const sd = (typeof DATA !== "undefined" && DATA && Array.isArray(DATA.sessionDates)) ? DATA.sessionDates : [];
      if (sd.length && r.listed >= sd[0]) {
        const idx = sd.findIndex((d) => d >= r.listed);
        const ageSessions = idx >= 0 ? (sd.length - idx) : null;
        if (ageSessions !== null && ageSessions <= 60) {
          const idState = r.ipoIdentityState || null;
          const t = idState === "verified"
            ? `IPO — identity verified, listed ${r.listed} (${ageSessions} session${ageSessions === 1 ? "" : "s"} ago)`
            : `IPO — listed ${r.listed} (${ageSessions} session${ageSessions === 1 ? "" : "s"} ago); no verified listing record in the identity file`;
          ipoGlyph = `<span class="chip-glyph chip-glyph-ipo" title="${t}">IPO</span>`;
        }
      }
    }
  } catch (_) { ipoGlyph = ""; }

  /* EP, the one filled glyph. The gap % and volume multiple in the tooltip come
     from the row's own epEvent (gapPct, reactionRvol) when present, and the
     tooltip degrades to the setup list alone when they are not — never a
     made-up number. The EP·E suffix is added by the max-2 assembly below. */
  try {
    if (isEpRow) {
      const ev = (r.epEvent && typeof r.epEvent === "object") ? r.epEvent : null;
      const bits = [];
      const gap = (ev && typeof ev.gapPct === "number" && isFinite(ev.gapPct)) ? ev.gapPct : null;
      const rv = (ev && typeof ev.reactionRvol === "number" && isFinite(ev.reactionRvol)) ? ev.reactionRvol : null;
      if (gap !== null) bits.push(`gap ${gap >= 0 ? "+" : ""}${gap.toFixed(1)}%`);
      if (rv !== null) bits.push(`reaction volume ${rv.toFixed(1)}x`);
      const nm = (Array.isArray(r.setups) && r.setups.length) ? ` (${r.setups.join(", ")})` : "";
      const detail = bits.length
        ? ` — ${bits.join(", ")}`
        : " — no gap/volume detail in this payload for this row";
      epGlyph = `<span class="chip-glyph chip-glyph-ep" title="Episodic pivot setup${nm}${detail}">EP</span>`;
    }
  } catch (_) { epGlyph = ""; }

  /* ■ — any other setup: a row carrying at least one setup that is not EP
     (EP already outranks it). Counted from the array, never inferred from a
     spelling. */
  try {
    if (!isEpRow && Array.isArray(r.setups) && r.setups.length > 0) {
      const n = r.setups.length;
      setupGlyph = `<span class="chip-glyph chip-glyph-setup" title="Setup present: ${r.setups.join(", ")} (${n} setup${n === 1 ? "" : "s"} on this row)">&#9632;</span>`;
    }
  } catch (_) { setupGlyph = ""; }

  /* Max TWO glyphs, priority EP > IPO > E > ■ (§6.3). Ranked into an array and
     sliced rather than written as nested ternaries, so the cap lives in exactly
     one place and no later branch can defeat it.

     EP·E is ONE composed glyph ("EP·E" reads as a single identifier), so the pair
     does not consume both slots — it is emitted joined and leaves the second slot
     free for IPO or ■. An earlier revision dereferenced picked[1] unconditionally
     and threw "Cannot read properties of undefined" on every chip whose only
     glyph was ■, which broke the whole Map render; the join below cannot
     index past the end, and the probe tools/sb_verify_glyphs.cjs fails loudly on
     any console error, which is how that was caught. */
  const glyphOrder = [
    ["ep", epGlyph],
    ["ipo", ipoGlyph],
    ["e", eGlyph],
    ["setup", setupGlyph],
  ].filter((g) => g[1]);
  let glyphsHtml = "";
  if (glyphOrder.length) {
    // EP keeps the "·E" suffix attached, so it counts as one entry not two.
    if (glyphOrder[0][0] === "ep" && glyphOrder[1] && glyphOrder[1][0] === "e") {
      glyphOrder[0] = ["ep", glyphOrder[0][1].replace("</span>", "&middot;E</span>")];
      glyphOrder.splice(1, 1);
    }
    const picked = glyphOrder.slice(0, 2);
    glyphsHtml = `<span class="chip-glyphs">${picked.map((g) => g[1]).join("")}</span>`;
  }

  let displayVal = unknown ? "n/a" : `${periodVal >= 0 ? "+" : ""}${periodVal.toFixed(1)}%`;
  if (STATE.colorMode === "rs" && r.rs20 !== null) displayVal = `${r.rs20 >= 0 ? "+" : ""}${r.rs20.toFixed(1)}pp`;
  else if (STATE.colorMode === "reactor" && r.reactor) displayVal = `${icon("bolt", 12)}${r.reactor.toFixed(1)}`;
  else if (STATE.colorMode === "range" && r.rangeUtil) displayVal = `${r.rangeUtil.toFixed(1)}x`;
  else if (STATE.colorMode === "vola" && r.rvol20) displayVal = `${r.rvol20.toFixed(1)}x`;
  const retSign = unknown ? " flat" : (periodVal > 0.05 ? " up" : (periodVal < -0.05 ? " down" : " flat"));

  // Row 1: ticker (truncated by CSS, title carries the full symbol) + up to two
  // top-right glyphs. Row 2: the return, always shown (previously the window-seq
  // branch below showed no return at all). "*" IPO suffix on the ticker is dropped
  // — the IPO state now lives only in the glyph, never duplicated.
  el.innerHTML = `<div class="chip-row1"><b class="chip-ticker" title="${r.s}">${r.s}</b>${thinTag}${glyphsHtml}</div>` +
    `<span class="chip-ret${retSign}">${displayVal}</span>${badgeHtml}`;

  // Row 3 (bottom edge): the 5-session persistence strip (§6.2). Source is
  // getStockCandles (last 6 closes → 5 returns), NOT r.seq. Skeleton until the
  // candle store is ready; fillVisibleChipDays() repaints once from initCandleStore.
  // Longer inset window (STATE.inset && STATE.period>1) keeps the existing window-
  // length seq strip — the one case the owner asked to preserve a longer view.
  if (STATE.inset && STATE.period > 1 && STATE.period <= MAX_BOXES) {
    const seq = document.createElement("div");
    seq.className = "seq" + (STATE.period > 7 ? " tight" : "");
    const days = (r.seq || []).slice(-STATE.period);
    if (days.length < STATE.period) {
      for (let k = 0; k < STATE.period - days.length; k++) {
        const miss = document.createElement("i"); miss.className = "miss"; seq.appendChild(miss);
      }
    }
    for (const d of days) {
      const box = document.createElement("i");
      box.style.background = colourReturn(d);
      seq.appendChild(box);
    }
    el.appendChild(seq);
  } else {
    const days = document.createElement("div");
    days.className = "chip-days";
    days.setAttribute("aria-hidden", "true");
    paintChipDaysEl(days, r);
    el.appendChild(days);
  }

  el.addEventListener("click", () => openCardChip(el, r.s));
  // A.1: the tile and its two state-carrying children are stamped by key — not by
  // a subtree walk, because the map builds ~2,600 of these and every rule would
  // re-query. The chip's own quantified title is preserved (never overwritten).
  applyExplainKey(el, "map-chip");
  const bEl = el.querySelector(".badge");
  if (bEl) applyExplainKey(bEl, explainBadgeKeyFor(bEl));
  const tEl = el.querySelector(".thin-tag");
  if (tEl) applyExplainKey(tEl, (r.adtvCr === null || r.adtvCr === undefined) ? "thin-tag-young" : "thin-tag");
  // LAST, after every innerHTML write above: paint the strata strips and the tier
  // content. See the note where `has-strata` is set — this call must stay here.
  paintChipStrataAndTiers(el, r, tier, splits);
  return el;
}

function formatRupees(val) {
  if (val === null || val === undefined || isNaN(val)) return "—";
  if (val >= 10000000) return "₹" + (val / 10000000).toFixed(2) + "Cr";
  if (val >= 100000) return "₹" + (val / 100000).toFixed(1) + "L";
  if (val >= 1000) return "₹" + (val / 1000).toFixed(1) + "k";
  return "₹" + Math.round(val);
}

function getThemeContext(r) {
  if (!DATA.themes && !DATA.industryThemes) return null;
  const t = (DATA.themes && DATA.themes.find((x) => x.name === r.sub)) ||
            (DATA.industryThemes && DATA.industryThemes.find((x) => x.name === r.ind));
  return t || null;
}

function getRankScore(r) {
  const t = getThemeContext(r);
  let themeWeight = 1.0;
  if (t && t.stateToken) {
    if (t.stateToken === "ACCEL") themeWeight = 1.2;
    else if (t.stateToken === "PERSIST") themeWeight = 1.0;
    else if (t.stateToken === "FADE") themeWeight = 0.8;
    else if (t.stateToken === "DETER") themeWeight = 0.6;
  }
  const rs63Pct = (r.rs63Pctile !== null && r.rs63Pctile !== undefined) ? r.rs63Pctile : (r.rs63 || 50);
  const rvolMult = Math.min(r.rvol20 !== null && r.rvol20 !== undefined ? r.rvol20 : 1.0, 4.0);
  return rs63Pct * rvolMult * themeWeight;
}

// Screen 4: Tactical Radar Shortlist View (Band 3)
// G48: setup lifecycle — recomputed per played-out criterion, live (settings card).
// lc kinds: "cur" = current consolidation (no breakout yet); "run" = prior base
// that broke out, post = [[date, close, ema10], ...] since the breakout session.
function lcPlayed(lc) {
  const c = STATE.lifecycle.criterion, n = STATE.lifecycle.n || 10;
  if (c === "r1") return false; // the store only lists breakouts still above their base low
  if (c === "nsess") return (lc.brkAgo || 0) >= n;
  return (lc.post || []).some((p) => p[1] < p[2]); // ema10: a close below the 10-session EMA
}
function lcStageOf(lc) {
  if (!lc) return null;
  if (lc.kind === "cur") return "forming";
  return lcPlayed(lc) ? "played" : (lc.brkAgo === 0 ? "breaking" : "running");
}
// G49: the row's primary lifecycle stage — current base wins; a symbol with no
// current base but a live older breakout keeps its running/breaking stage.
function primaryStage(r) {
  const cur = r.lc ? (r.stage === "played" ? "played" : lcStageOf(r.lc)) : null;
  if (cur) return cur;
  return lcStageOf(r.lcPrior);
}
// ============================================================================
// The card layer (traffic lights · geometry strip · consequence/why · meters ·
// 40-candle chart · the card itself) MOVED to ui/js/card.js — Phase 3 of the V1
// redesign: ONE component, renderStockCard(row, {mode, density}), used by the Pro
// radar and the Beginner lists (BUILD_GUIDE_V1_REDESIGN_2026-09-22 §3.1/§3.2).
// Nothing here re-implements a card formula: this file only calls
// renderStockCard / makeStockCardEl / mountMiniCandles / fillVisibleMiniCandles.
// The lifecycle predicates above (lcPlayed/lcStageOf/primaryStage) stay here —
// the card's B light reads primaryStage, and the stage-grouped radar uses it too.
// ============================================================================

function renderRadar() {
  const allRows = allActiveRows();
  const cEp = document.getElementById("cards-ep");
  const cIpo = document.getElementById("cards-ipo");
  const cPb = document.getElementById("cards-pullback");
  const cSq = document.getElementById("cards-squeeze");
  // P1-11: the list host is #radar-sections (created in its shell position if a
  // preview was built from an older artifact). The legacy #cards-* containers
  // stay in the shell, hidden, but the radar no longer needs them.
  if (!document.getElementById("radarwrap")) return;

  // C6 (2026-09-27): the legacy "Band 3 · Shortlist — current session only
  // (EOD) · n names · n rows · n NEW tonight · hide carried-over · Safe
  // Execution Only…" banner and the "Group by base stage" checkbox were
  // pre-Desk-V2 chrome, unconditionally hidden here on every screen (not
  // gated on todayScreenActive()) — i.e. never shown on TODAY nor on the
  // Explore "setups" screen (ui/js/explore.js SCREENS.setups uses this same
  // #radarwrap host). Deleted from ui/html/shell.html rather than hidden;
  // STATE.hideCarriedOver / STATE.safeExecOnly / STATE.radarGroupStage stay
  // at their default (false) — filtering logic elsewhere that reads them is
  // untouched. "Position sizing" is kept — it drives real capital/risk/max-
  // exposure inputs read by computeLevels.

  // Sync toolbar input controls with STATE
  const inpCap = document.getElementById("inp-capital");
  const inpRisk = document.getElementById("inp-risk-pct");
  const inpMax = document.getElementById("inp-max-exp");
  const cbFresh = document.getElementById("cb-hide-fresh");
  if (cbFresh) {
    if (STATE.hideFreshListings === undefined) STATE.hideFreshListings = false;
    cbFresh.checked = STATE.hideFreshListings;
    cbFresh.onchange = () => { STATE.hideFreshListings = cbFresh.checked; renderRadar(); };
  }
  const inpMinPrice = document.getElementById("inp-min-price");
  if (inpMinPrice && document.activeElement !== inpMinPrice) inpMinPrice.value = STATE.minPrice || 0;
  if (inpCap && document.activeElement !== inpCap) inpCap.value = SIZING_INPUTS.capital.raw;
  if (inpRisk && document.activeElement !== inpRisk) inpRisk.value = SIZING_INPUTS.riskPct.raw;
  if (inpMax && document.activeElement !== inpMax) inpMax.value = SIZING_INPUTS.maxExpPct.raw;
  updateSizingInputStatus();

  // G49: stage-aware radar toggles (STATE.radarGroupStage has no UI control since
  // C6 2026-09-27 removed #cb-group-stage from shell.html; it stays at its
  // default false, and the filtering below that reads it is untouched)
  const cbPlayed = document.getElementById("cb-show-played");
  if (cbPlayed) {
    if (STATE.showPlayed === undefined) STATE.showPlayed = false;
    cbPlayed.checked = STATE.showPlayed;
    cbPlayed.onchange = () => { STATE.showPlayed = cbPlayed.checked; renderRadar(); };
  }
  const lblPlayed = document.getElementById("lbl-show-played");
  if (lblPlayed) lblPlayed.style.display = STATE.radarGroupStage ? "" : "none";

  // Candidate setup pool across all active rows
  const setupCandidates = allRows.filter((r) => r.setups && r.setups.length > 0);

  // Filtered by global search / sector / industry / universe
  let rows = filteredRows().filter((r) => r.setups && r.setups.length > 0 && (r.ladder || 0) < 2);
  // §2.7 O1 (supersedes G47): a wide base is GRADED, never removed — those are the
  // names with the most room to run. They stay in the pool; the plan's stop band goes
  // 'wide' (levels.js §2.5), which sizes them down, and the card prints that verdict
  // (card.js: the band word on the strip + the "graded, sized down" hover line).
  // G33-CONF: sort by confidence descending (highest conviction first)
  // FIX 2026-10-11: the confidence sort was overwritten by the bucket sorts below (one ranking: paBuckets)
  if (STATE.hideFreshListings) {
    rows = rows.filter((r) => (r.hist || 0) >= 21); // G21: fresh listings have no ADTV baseline
  }
  if (STATE.minPrice > 0) {
    rows = rows.filter((r) => (r.px || 0) >= STATE.minPrice); // G21: price floor
  }
  if (STATE.safeExecOnly) {
    rows = rows.filter((r) => {
      if (r.hazards && (r.hazards.includes("T2T") || r.hazards.includes("CIRCUIT_2PCT"))) return false;
      if (r.adtvCr !== null && r.adtvCr < 1.0) return false;
      const gRes = evaluateStockGates(r);
      if (gRes.enabled && !gRes.passed) return false;
      return true;
    });
  }

  // Hide carried-over filter if active
  let eligibleRows = STATE.hideCarriedOver ? rows.filter((r) => r.isNew) : rows;

  // Desk V2 §5.2: All setups tabs (Ready · Almost · Not tradeable · Watch · New listings)
  const tabWrap = document.getElementById("radar-tabs");
  if (tabWrap && !tabWrap.__wired) {
    tabWrap.__wired = true;
    tabWrap.querySelectorAll(".radar-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        STATE.radarTab = btn.getAttribute("data-tab") || "ready";
        renderRadar();
      });
    });
  }
  const curTab = STATE.radarTab || "ready";
  if (tabWrap) {
    tabWrap.querySelectorAll(".radar-tab").forEach((btn) => {
      const isCur = btn.getAttribute("data-tab") === curTab;
      btn.classList.toggle("on", isCur);
      btn.setAttribute("aria-selected", isCur ? "true" : "false");
    });
  }

  const nlHost = document.getElementById("all-setups-nl");
  const secHost = document.getElementById("radar-sections");
  if (curTab === "new-listings") {
    if (secHost) secHost.style.display = "none";
    if (nlHost) {
      nlHost.style.display = "block";
      if (typeof renderNewListings === "function") renderNewListings("all-setups-nl");
    }
    return;
  }
  if (nlHost) nlHost.style.display = "none";
  if (secHost) secHost.style.display = "";

  const queueBuckets = paBuckets(eligibleRows);
  if (tabWrap) tabWrap.querySelectorAll(".radar-tab").forEach(btn => {
    const key=btn.dataset.tab, list=key==="not-tradeable"?queueBuckets.hidden:queueBuckets[key];
    const names={ready:"Ready",almost:"Almost", "not-tradeable":"Not tradeable",watch:"Watch","new-listings":"New listings"};
    btn.textContent=names[key]+(list?" ("+list.length+")":"");
  });
  if (["ready","almost","not-tradeable"].includes(curTab)) {
    eligibleRows=(curTab==="not-tradeable"?queueBuckets.hidden:queueBuckets[curTab]).map(x=>x.row);
  }
  // The tab and queue consume the same existing plan/readiness classifier.
  if (curTab === "watch") {
    eligibleRows = eligibleRows.filter((r) => {
      return (typeof STATE !== "undefined" && Array.isArray(STATE.watchlist) && STATE.watchlist.indexOf(r.s) >= 0) || (r.stage === "watch") || (r.watch === true);
    });
  }

  // FIX 2026-10-11: only the tag names the builder emits (DAY1_EP / DELAYED_EP were never written)
  const eps = eligibleRows.filter((r) => ["EP_EVENT", "EP_DELAYED", "UNVERIFIED", "EP_AHEAD"].some((t) => r.setups.includes(t)));
  const ipos = eligibleRows.filter((r) => r.setups.includes("IPO_BREAKOUT") || r.setups.includes("IPO_SETUP"));
  const pullbacks = eligibleRows.filter((r) => r.setups.includes("MA_PULLBACK"));
  const squeezes = eligibleRows.filter((r) => r.setups.includes("SQUEEZE"));

  // Sort each column by rank score descending
  eps.sort((a, b) => getRankScore(b) - getRankScore(a));
  ipos.sort((a, b) => getRankScore(b) - getRankScore(a));
  pullbacks.sort((a, b) => getRankScore(b) - getRankScore(a));
  squeezes.sort((a, b) => getRankScore(b) - getRankScore(a));

  // ── P1-11 (addendum §3.3): ONE LIST PER FAMILY ────────────────────────────
  // The 4-family-column grid is deleted (.radar-grid is hidden by the CSS block
  // appended in ui/css/app.css; the shell keeps its markup so the ids the older
  // probes read stay resolvable). Each family is now a stacked, collapsible
  // section with an Unidesk-style header: name · count · N actionable · gate
  // note. Section counts are computed FROM THE ROWS RENDERED in the section, so
  // a header can never disagree with the list under it (the old header said
  // `30 names` while the columns said 62/59/300/11).
  let sections;
  let stageNoBase = 0;
  if (STATE.radarGroupStage) {
    // G49 kept: the same rows regrouped by lifecycle stage — four sections
    // instead of four columns.
    const stageGroups = { breaking: [], running: [], forming: [], played: [] };
    eligibleRows.forEach((r) => {
      const st = primaryStage(r);
      if (st && stageGroups[st]) stageGroups[st].push(r);
      else stageNoBase += 1;
    });
    Object.values(stageGroups).forEach((g) => g.sort((a, b) => getRankScore(b) - getRankScore(a)));
    sections = [
      { key: "st-breaking", title: "Breakouts Today", tag: "BREAKING", rows: stageGroups.breaking },
      { key: "st-running", title: "Running Breakouts", tag: "RUNNING", rows: stageGroups.running },
      { key: "st-forming", title: "Forming Bases", tag: "FORMING", rows: stageGroups.forming },
      { key: "st-played", title: "Played Out", tag: "PLAYED", rows: STATE.showPlayed ? stageGroups.played : [] },
    ];
    const noBaseEl = document.getElementById("stage-nobase-note");
    if (noBaseEl) {
      const legend = "stage view — sections: Break today → Running → Forming → Played (base failed)";
      noBaseEl.textContent = stageNoBase > 0 ? `${legend} · ${stageNoBase} skipped — no base yet (young/unmapped)` : legend;
    }
  } else {
    sections = [
      { key: "ep", title: "Earnings & Episodic", tag: "EP_EVENT", rows: eps },
      { key: "ipo", title: "IPO Base", tag: "IPO_BREAKOUT", rows: ipos },
      { key: "pullback", title: "MA Pullback", tag: "MA_PULLBACK", rows: pullbacks },
      { key: "squeeze", title: "Coiling Squeeze", tag: "SQUEEZE", rows: squeezes },
    ];
    const noBaseEl = document.getElementById("stage-nobase-note");
    if (noBaseEl) noBaseEl.textContent = "";
  }

  // The sections render their own headers and rows; the counts below are read
  // back from the DOM the renderer produced.
  // Part K (P3-05): the Focus Zone is the FIRST block on this screen — above the
  // family sections. It reads every active row (not the filtered list) and never
  // blocks the sections below it when it has nothing to show.
  // P3-08 item 5: the `New listings` fresh-IPO scouting strip renders immediately
  // ABOVE the Focus Zone cards (it creates #nl-strip before #fz-zone when the
  // shell did not carry it) and stays empty + hidden without payload.ipoRadar.
  try { renderNewListings("nl-strip"); } catch (_) { /* the strip is never fatal */ }
  try { renderFocusZone(allRows); } catch (_) { /* the zone is never fatal */ }
  // PART A (P3-10): the three buckets replace the four family sections. The G49
  // stage view keeps its own stage sections — that toggle asks a different
  // question, and both lists are built from the same rows.
  let paRows = eligibleRows;
  if (STATE.paFilter === "new") {
    paRows = eligibleRows.filter((r) => r.isNew === true);
  } else if (STATE.paFilter === "dropped") {
    const gone = (function () { try { return Array.isArray(DATA.transitionsGone) ? DATA.transitionsGone : []; } catch (_) { return []; } })();
    const names = new Set(gone.map((g) => (typeof g === "string") ? g : (g && g.s)));
    paRows = eligibleRows.filter((r) => names.has(r.s));
  }
  const rendered = STATE.radarGroupStage ? renderRadarSections(sections) : renderSetupsBuckets(paRows);
  // P1-16 (addendum §4.2): the ONE-PASS entry choreography — rows slide up 12px
  // and fade in, 30ms apart, first 12 rows per section; static under reduced
  // motion; never on a re-render inside the same entry. The result is kept for
  // the Gate V probe (tools/v_probe.cjs) — the DOM is the real proof either way.
  try { window.__V_ENTRY_LAST = radarEntryChoreography(); } catch (_) { /* never fatal */ }
  // (f) audit fix (2026-09-23): the header counts come from the SAME source the
  // buckets just computed (the renderSetupsBuckets read-back) — one source, no
  // second query, so the header can never disagree with the list under it. The
  // old line read the rendered-symbol set (`413 names · 435 rows`) while the
  // buckets listed 556 rows; the names/rows/ready/almost/hidden numbers below
  // are the bucket lengths themselves.
  const paReadback = STATE.radarGroupStage ? null : (function () { try { return window.__PA_BUCKETS || null; } catch (_) { return null; } })();
  const visibleCardSymbols = new Set(rendered.symbols);
  const totalVisibleRows = rendered.rows;
  const totalRankCutSuppressed = rendered.totalHidden;
  void cEp; void cIpo; void cPb; void cSq;   // the legacy column containers stay in the shell, unused

  // Update Shortlist counts in header
  const totalVisibleNames = visibleCardSymbols.size;
  const totalNewNames = eligibleRows.filter((r) => r.isNew && visibleCardSymbols.has(r.s)).length;
  const stCounts = document.getElementById("st-counts");
  if (stCounts) {
    // P1-11: a name can be listed in more than one family (a setup can fire two
    // detectors), so the header names BOTH numbers — the unique names and the
    // rows the sections actually list — instead of one number that disagrees
    // with the counts underneath it (the addendum's `30 names` vs 62/59/300/11).
    if (paReadback && typeof paReadback.ready === "number") {
      stCounts.textContent = `${paReadback.unique} names \u00b7 ${paReadback.total} rows \u00b7 ${paReadback.ready} ready \u00b7 ${paReadback.almost} almost \u00b7 ${paReadback.hidden} hidden`;
    } else {
      stCounts.textContent = `${totalVisibleNames} names \u00b7 ${totalVisibleRows} rows \u00b7 ${totalNewNames} NEW tonight`;
    }
  }

  // Itemised Suppression Bar
  const subAdtvCount = setupCandidates.filter((r) => (r.adtvCr || 0) < (STATE.minAdtv || 2.0)).length;
  const etfCount = (DATA.etfRows ? DATA.etfRows.filter((r) => r.setups && r.setups.length > 0).length : 0) +
                   (DATA.rows ? DATA.rows.filter((r) => r.etf && r.setups && r.setups.length > 0).length : 0);
  const carriedHiddenCount = STATE.hideCarriedOver ? rows.filter((r) => !r.isNew).length : 0;
  // §2.7 O1 + C2: the headline counts what is actually off the screen. Wide-base names
  // are no longer a removal (they are graded and sized down), so they are not counted here.
  // P1-11: "below rank cut" now counts the rows folded behind a `show more` control.
  const totalSuppressed = subAdtvCount + etfCount + totalRankCutSuppressed + carriedHiddenCount;

  const suppEl = document.getElementById("shortlist-suppression");
  if (suppEl) {
    // A5: the words voice says "sub-threshold traded volume" — `ADTV` is jargon.
    const wordsNow = (function () { try { return SC_IS_BEGINNER(STATE.mode); } catch (_) { return false; } })();
    suppEl.innerHTML = `\u2298 ${totalSuppressed} suppressed: ${subAdtvCount} sub-threshold ${wordsNow ? "traded volume" : "ADTV"} \u00b7 ${etfCount} ETFs \u00b7 ${totalRankCutSuppressed} behind show more${STATE.hideCarriedOver ? ` \u00b7 ${carriedHiddenCount} carried-over hidden` : ""}`;
  }
}

// ── P1-11: the family sections ──────────────────────────────────────────────
// One list per family, stacked, collapsible, each with an Unidesk-style header
// (`IPO Base  4  0 actionable  <gate note>`). The LARGEST ACTIONABLE family is
// open first; the rest start closed. At most RADAR_MAX_ROWS rows are visible
// before a `show more` control — the rows behind it are in the DOM (so the
// header's count equals the rows listed) but hidden, and they are painted only
// when they are revealed.
const RADAR_MAX_ROWS = 12;
function radarLevels(r) {
  try {
    if (typeof computeLevels !== "function") return null;
    return computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
  } catch (_) { return null; }
}
// "Actionable" today = a live, un-refused plan whose price is AT the trigger.
// (The Part A buckets will refine this; the header's own definition is the one
// the copy registry carries: `radar-sec-act`.)
function radarRowActionable(r) {
  const lv = radarLevels(r);
  if (!lv) return false;
  return lv.stopBand !== "refuse" && lv.entryState === "at";
}
// The gate note — what the family is waiting for tonight, from its own rows.
function radarGateNote(rows, act) {
  if (!rows.length) return "no name in this family tonight";
  if (act > 0) return `${act} at the trigger — ready to plan`;
  let best = null;
  let any = false;
  rows.forEach((r) => {
    const lv = radarLevels(r);
    if (!lv || lv.distPct === null || lv.distPct === undefined || !isFinite(lv.distPct)) return;
    any = true;
    if (lv.distPct > 0 && (best === null || lv.distPct < best)) best = lv.distPct;
  });
  if (best !== null) return `none at the trigger tonight — closest needs +${best.toFixed(1)}%`;
  if (any) return "every name is past its trigger — waiting for a pullback";
  return "no plan in this family tonight";
}
// ════════════════════════════════════════════════════════════════════════════
// P1-16 (addendum §4.2, radar rows) — THE ONE-PASS ENTRY CHOREOGRAPHY.
// ----------------------------------------------------------------------------
// The Setups screen's rows slide up 12px and fade in, 30ms apart, first 12 rows
// of each section (the guide's own numbers); sections cascade 40ms apart so the
// list arrives top-down. Rules this must keep:
//   · ONE pass per view ENTRY — armed by the view switcher, consumed by the
//     first mount; a re-render inside the same entry animates nothing;
//   · never looping (iteration-count 1, fill both, the class is removed on
//     animationend so a finished animation can never beat :hover again);
//   · completely STATIC under prefers-reduced-motion (zero animation frames —
//     the CSS is inside a reduce guard and the JS never arms the class);
//   · values never move (R4): only transform + opacity animate.
// The morph handoffs in ui/js/motion.js are untouched by this block.
// ════════════════════════════════════════════════════════════════════════════
let vRadarEntryArmed = true;       // armed on a view entry; consumed by the first mount
const V_ENTRY_ROWS = 12;           // first 12 rows only (guide §4.2)
const V_ENTRY_ROW_STEP = 30;       // 30ms stagger (guide §4.2)
const V_ENTRY_SEC_STEP = 40;       // sections 40ms apart (so the cascade reads)
function vEntryReduced() {
  try { return !!(window.SatMapsMotion && window.SatMapsMotion.prefersReducedMotion && window.SatMapsMotion.prefersReducedMotion()); } catch (_) { return false; }
}
function radarEntryChoreography() {
  const res = { played: false, reason: "", sections: 0, rows: 0 };
  const host = document.getElementById("radar-sections");
  if (!host) { res.reason = "no-host"; return res; }
  const secs = Array.prototype.slice.call(host.querySelectorAll(".radar-section, .pa-bucket"));
  if (!secs.length) { res.reason = "no-sections"; return res; }
  if (!vRadarEntryArmed) { res.reason = "already-played"; return res; }
  vRadarEntryArmed = false;
  if (vEntryReduced()) { res.reason = "reduced-motion-static"; return res; }  // 0 frames
  let armed = 0;
  secs.forEach((sec, si) => {
    const rows = sec.querySelectorAll(".cand-row");
    const n = Math.min(V_ENTRY_ROWS, rows.length);
    for (let i = 0; i < n; i++) {
      const el = rows[i];
      // A row inside a COLLAPSED section is not on screen: arming it would leave a
      // pending animation that only plays when the section is opened later — a
      // second pass, and the one-pass rule (and the reduced-motion rule) would be
      // broken. Only rows the first paint actually shows are armed.
      const body = el.closest ? el.closest(".radar-sec-body, .pa-bucket-body") : null;
      if (body && body.hasAttribute("hidden")) continue;
      try {
        el.style.setProperty("--v-delay", (si * V_ENTRY_SEC_STEP + i * V_ENTRY_ROW_STEP) + "ms");
        el.classList.add("v-enter");
        el.addEventListener("animationend", () => {
          el.classList.remove("v-enter");
          try { el.style.removeProperty("--v-delay"); } catch (_) {}
        }, { once: true });
      } catch (_) { /* the intro is never fatal */ }
      armed += 1;
    }
    res.sections += 1;
    res.rows += armed;
    armed = 0;
  });
  res.played = res.rows > 0;
  if (!res.played) res.reason = "no-rows";
  return res;
}

function renderRadarSections(sections) {
  let host = document.getElementById("radar-sections");
  const out = { sections: 0, rows: 0, hidden: 0, symbols: [], counts: [] };
  if (!host) {
    // The list host ships in ui/html/shell.html; a preview built from an older
    // artifact (tools/p8_preview.cjs substitutes ui/ sources, not the shell) does
    // not carry it yet, so the container is created in its shell position —
    // directly above the suppression bar, inside #radarwrap. Same element, same
    // id: the next build finds the shell's own node and this branch never runs.
    const wrap = document.getElementById("radarwrap");
    if (!wrap) return out;
    host = document.createElement("div");
    host.className = "radar-sections";
    host.id = "radar-sections";
    const supp = document.getElementById("shortlist-suppression");
    if (supp && supp.parentNode === wrap) wrap.insertBefore(host, supp);
    else wrap.appendChild(host);
  }
  // belt-and-braces with the CSS rule: the legacy grid is never shown
  const grid = document.querySelector("#radarwrap .radar-grid");
  if (grid) grid.style.display = "none";
  if (!STATE.radarSecOpen) STATE.radarSecOpen = {};
  if (!STATE.radarShown) STATE.radarShown = {};
  // the largest actionable family opens first (ties → the largest list)
  if (!STATE.radarSecOpenInit) {
    const ranked = sections.map((s) => {
      let act = 0;
      s.rows.forEach((r) => { if (radarRowActionable(r)) act += 1; });
      return { key: s.key, act, n: s.rows.length };
    }).sort((a, b) => (b.act - a.act) || (b.n - a.n));
    sections.forEach((s) => { STATE.radarSecOpen[s.key] = ranked.length ? (s.key === ranked[0].key) : false; });
    STATE.radarSecOpenInit = true;
  }
  host.innerHTML = "";
  sections.forEach((s) => {
    let act = 0;
    s.rows.forEach((r) => { if (radarRowActionable(r)) act += 1; });
    const open = !!STATE.radarSecOpen[s.key];
    const shown = (STATE.radarShown[s.key] === undefined) ? RADAR_MAX_ROWS : STATE.radarShown[s.key];
    const note = radarGateNote(s.rows, act);
    const sec = document.createElement("div");
    sec.className = "radar-section";
    sec.setAttribute("data-fam", s.key);
    sec.innerHTML = `<div class="radar-sec-head" role="button" tabindex="0" aria-expanded="${open ? "true" : "false"}"${explainAttrs("radar-sec-head")}>` +
      `<span class="rs-caret" aria-hidden="true">\u25be</span>` +
      `<span class="rs-name">${htmlEscape(s.title)}</span>` +
      `<span class="rs-count num"${explainAttrs("radar-sec-count")}>${s.rows.length}</span>` +
      `<span class="rs-act${act > 0 ? " rs-act-on" : ""}"${explainAttrs("radar-sec-act")}>${act} actionable</span>` +
      `<span class="rs-note"${explainAttrs("radar-sec-note")}>${htmlEscape(note)}</span></div>` +
      `<div class="radar-sec-body"${open ? "" : " hidden"}><div class="radar-sec-list"></div></div>`;
    host.appendChild(sec);
    const list = sec.querySelector(".radar-sec-list");
    s.rows.forEach((r, i) => {
      const el = makeCandRow(r, { mode: STATE.mode, rank: i + 1, paint: i < shown });
      if (!el) return;
      el.setAttribute("data-fam", s.tag);
      if (i >= shown) el.classList.add("cr-hidden");
      list.appendChild(el);
      try { applyExplain(el); } catch (_) { /* copy is never fatal */ }
      out.symbols.push(r.s);
      out.rows += 1;
      if (i >= shown) out.hidden += 1;
    });
    if (s.rows.length > RADAR_MAX_ROWS) {
      const hidden = Math.max(0, s.rows.length - shown);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cr-more";
      btn.textContent = hidden > 0 ? `show more (+${hidden})` : "show fewer";
      try {
        const t = explain("cr-more");
        if (t) { btn.setAttribute("data-explain", "cr-more"); btn.setAttribute("aria-describedby", "exp-cr-more"); btn.title = t; }
      } catch (_) { /* copy is never fatal */ }
      btn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        const cur = (STATE.radarShown[s.key] === undefined) ? RADAR_MAX_ROWS : STATE.radarShown[s.key];
        STATE.radarShown[s.key] = (s.rows.length - cur > 0) ? (cur + RADAR_MAX_ROWS) : RADAR_MAX_ROWS;
        renderRadar();
      });
      list.appendChild(btn);
    }
    const head = sec.querySelector(".radar-sec-head");
    const toggle = () => {
      STATE.radarSecOpen[s.key] = !STATE.radarSecOpen[s.key];
      renderRadar();
    };
    head.addEventListener("click", toggle);
    head.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(); } });
    out.sections += 1;
    out.counts.push({ key: s.key, head: s.rows.length, rows: sec.querySelectorAll(".cand-row").length });
  });
  return out;
}


// ============================================================================
// PART A (plan 3 P3-10 … P3-21) — THE SETUPS SCREEN (uplift Part A).
// ----------------------------------------------------------------------------
// Three buckets instead of four family columns, one row per stock (families
// become tags), one summary line, one plain sentence per row, the trigger
// ladder, the portfolio heat bar and the strength map. Every number on this
// screen comes from computeLevels(row) (ui/js/levels.js) or the payload; the
// tag/edge-chip/sentence/heat helpers live in ui/js/card.js
// (window.SatMapsPartA) so there is exactly ONE implementation of each.
// The dimmed state is DELETED (A2): hiding is better than greying out.
// ============================================================================
const PA_MAX_ROWS = 12;
const PA_LADDER_H = 96;                 // A9: full width × 96px canvas
const PA_LADDER_X = { min: -3, max: 4 }; // ADR axis
const PA_MAP_SIZE = 320;                // A13: 320×320 panel
function paApi() { try { return (typeof window !== "undefined" && window.SatMapsPartA) ? window.SatMapsPartA : null; } catch (_) { return null; } }
function paSettings() {
  return { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
}
function paLevelsOf(r) {
  try { if (typeof computeLevels !== "function") return null; return computeLevels(r, paSettings()); }
  catch (_) { return null; }
}
function paRegimeWord() {
  try { return (DATA && DATA.regime && DATA.regime.regime) ? String(DATA.regime.regime) : null; } catch (_) { return null; }
}
// A3's regime clause — the three words the doc fixes, nothing else.
function paRegimeClause() {
  const reg = paRegimeWord();
  if (reg === "BULL") return "at least 60% of eligible stocks are above their 50-day average (BULL); normal size";
  if (reg === "CHOP") return "more than 40% but less than 60% of eligible stocks are above their 50-day average (CHOP); be selective";
  if (reg === "BEAR") return "40% or fewer eligible stocks are above their 50-day average (BEAR); fewer, smaller trades";
  return "market state unavailable; position size is unknown";
}

// ── A2 · the three buckets ─────────────────────────────────────────────────
// READY = entryState at/extended AND stopBand normal/wide AND the liquidity cap
// not binding to zero. ALMOST = below the trigger or entryState wait.
// NOT TRADEABLE = the rest (too thin, stop refused, chase, hard to sell/locked).
// Every row lands in exactly ONE bucket, and `why` names the reason so the
// collapsed line can group them (never a fourth "other" pile).
function paBucketOf(r, lv) {
  const row = r || {};
  const hz = Array.isArray(row.hazards) ? row.hazards : [];
  const flags = Array.isArray(lv && lv.flags) ? lv.flags : [];
  if (!lv) return { bucket: "hidden", why: "other" };
  if (flags.indexOf("refuse-sizing-input") >= 0) return { bucket: "hidden", why: "settings" };
  if (lv.stopBand === "refuse") {
    if (flags.indexOf("refuse-stop-too-wide") >= 0) return { bucket: "hidden", why: "wide" };
    if (flags.indexOf("refuse-illiquid") >= 0) return { bucket: "hidden", why: "thin" };
    if (flags.indexOf("refuse-no-size") >= 0 || flags.indexOf("refuse-cost-viability") >= 0) return { bucket: "hidden", why: "risk" };
    return { bucket: "hidden", why: "other" };
  }
  if (lv.entryState === "chase") return { bucket: "hidden", why: "chase" };
  if (hz.indexOf("T2T") >= 0 || hz.some((h) => /^CIRCUIT/.test(h))) return { bucket: "hidden", why: "hard" };
  if (!(lv.shares >= 1)) return { bucket: "hidden", why: "thin" };
  // F1: READY is only 'at' or 'extended'. 'below' (more than 0.5 ADR under the
  // pivot) and 'wait' are ALMOST. planTradeBucket is the one mapping.
  const trade = (typeof planTradeBucket === "function") ? planTradeBucket(lv.entryState) : null;
  if (trade === "ready") return { bucket: "ready", why: null };
  if (trade === "almost") return { bucket: "almost", why: lv.entryState === "wait" ? "wait" : "below" };
  return { bucket: "hidden", why: "wide" };
}
// One row per stock, deduplicated by `s`; a stock's families become the tags on
// that single row (the old grid listed SHIVAUM twice, once per family column).
function paDedupe(rows) {
  const bySym = new Map();
  const order = [];
  (rows || []).forEach((r) => {
    const sym = r ? r.s : null;
    if (!sym) return;
    if (!bySym.has(sym)) {
      bySym.set(sym, { row: r, setups: (Array.isArray(r.setups) ? r.setups.slice(0) : []) });
      order.push(sym);
      return;
    }
    const rec = bySym.get(sym);
    (Array.isArray(r.setups) ? r.setups : []).forEach((f) => { if (f && rec.setups.indexOf(f) < 0) rec.setups.push(f); });
  });
  return order.map((sym) => {
    const rec = bySym.get(sym);
    if (rec.setups.length === (Array.isArray(rec.row.setups) ? rec.row.setups.length : 0)) return rec.row;
    const merged = Object.assign({}, rec.row, { setups: rec.setups });
    return merged;
  });
}
function paGradeRank(r) {
  const g = (r && r.grade) ? ((typeof r.grade === "string") ? r.grade : r.grade.letter) : null;
  return g === "A" ? 0 : (g === "B" ? 1 : (g === "C" ? 2 : 3));
}
function paBuckets(rows) {
  const out = { ready: [], almost: [], hidden: [], why: { thin: [], wide: [], chase: [], hard: [], settings: [], risk: [], other: [] }, dupes: 0, unique: 0, total: 0 };
  const seen = new Set();
  const deduped = paDedupe(rows || []);
  out.unique = deduped.length;
  (rows || []).forEach((r) => { if (r && r.s) seen.add(r.s); });
  out.dupes = (rows || []).length - seen.size;
  const fixture = STATE.paFixtureEmpty === true;
  deduped.forEach((r) => {
    const lv = paLevelsOf(r);
    let b = fixture ? { bucket: "hidden", why: "thin" } : paBucketOf(r, lv);
    const rec = { row: r, lv: lv, bucket: b.bucket, why: b.why };
    out[b.bucket].push(rec);
    if (b.bucket === "hidden") out.why[b.why] ? out.why[b.why].push(rec) : out.why.wide.push(rec);
  });
  out.ready.sort((a, b) => (paGradeRank(a.row) - paGradeRank(b.row)) || (((b.lv && b.lv.rr) || -Infinity) - ((a.lv && a.lv.rr) || -Infinity)));
  out.almost.sort((a, b) => {
    const da = (a.lv && a.lv.distPct !== null && isFinite(a.lv.distPct)) ? a.lv.distPct : Infinity;
    const db = (b.lv && b.lv.distPct !== null && isFinite(b.lv.distPct)) ? b.lv.distPct : Infinity;
    return da - db;
  });
  out.total = deduped.length;
  return out;
}
// The A8 "closest" row: the ALMOST row with the smallest distance to its trigger.
function paClosest(b) {
  let best = null;
  b.almost.forEach((x) => {
    const d = (x.lv && x.lv.distPct !== null && isFinite(x.lv.distPct)) ? x.lv.distPct : null;
    if (d === null) return;
    if (!best || d < best.d) best = { rec: x, d };
  });
  return best;
}
// A3 + A11 + A8, ONE string (the counts are the buckets' own lengths).
function paSummaryText(b) {
  const reg = paRegimeWord();
  /* V1-C (2026-10-07, amateur-comprehension pass): this was a three-part middle-dot
     chain followed by an arrow, and it is the first line of the Setups screen.
     "Market BEAR → 40% or fewer eligible stocks are above their 50-day average" reads
     as an arrow between two unrelated facts to anyone who does not already know the
     regime rule. Same counts, same order, same disclosures — now sentences. */
  let txt = `Tonight: ${b.ready.length} ready, ${b.almost.length} almost ready, ${b.hidden.length} not tradeable.`;
  if (reg) txt += ` The market is ${reg}: ${paRegimeClause()}.`;
  const o = (function () { try { return (DATA && DATA.outcomes) ? DATA.outcomes : null; } catch (_) { return null; } })();
  const rr = o && o.regimes && reg ? o.regimes[reg] : null;
  if (rr && typeof rr.n === "number" && rr.n >= 100) {
    txt += ` Reference only, not a validated edge: in ${reg} the past hit rate was ${rr.winPct}% across ${Number(rr.n).toLocaleString("en-IN")} cases.`;
  }
  return txt;
}
function paEmptyText(b) {
  const reg = paRegimeWord() || "unknown";
  const close = paClosest(b);
  let txt = `No plan meets the current entry and sizing checks. That is a valid result for the ${reg} market state.`;
  if (close) {
    const d = close.d;
    txt += ` Closest: ${close.rec.row.s} needs +${Math.abs(d).toFixed(1)}%.`;
  }
  return txt;
}
// A12 — what changed since yesterday. Never hidden, even at zero.
// item 10 (owner-gate audit 2026-09-27): build_theme_matrix.py marks a row
// isNew=true whenever it finds no prior-session snapshot to diff its setups
// against (prior_session_setups stays {} → every row's setup_age defaults to 1
// → is_new = True for ALL of them — "+437 new tonight · −0 dropped" on a build
// with no snapshot history yet). That builder file is out of scope for this
// pass, and there is no separate "prior session available" flag in the payload
// to read directly, so it is inferred here: if essentially every setup-bearing
// row is "new" the comparison is almost certainly unavailable, not a
// genuinely all-new session (a real all-new night practically never happens —
// most setups persist a session or more). `priorAvailable` lets the header hide
// the chip instead of asserting every name is new.
function paChanged() {
  let isNew = 0, dropped = 0, priorAvailable = true;
  try {
    const rows = (STATE.paBucketsRows && STATE.paBucketsRows.length) ? STATE.paBucketsRows : [];
    const withSetups = rows.filter((r) => r && Array.isArray(r.setups) && r.setups.length);
    isNew = withSetups.filter((r) => r.isNew === true).length;
    priorAvailable = !(withSetups.length >= 20 && isNew >= withSetups.length * 0.98);
  } catch (_) { isNew = 0; priorAvailable = true; }
  try { dropped = Array.isArray(DATA && DATA.transitionsGone) ? DATA.transitionsGone.length : 0; } catch (_) { dropped = 0; }
  return { isNew, dropped, priorAvailable };
}

// ── the hosts ──────────────────────────────────────────────────────────────
// #pa-head is created (once) directly above the list host, inside #radarwrap —
// the same insert-or-find shape renderRadarSections uses for #radar-sections.
function paListHost() {
  let host = document.getElementById("radar-sections");
  if (host) return host;
  const wrap = document.getElementById("radarwrap");
  if (!wrap) return null;
  host = document.createElement("div");
  host.className = "radar-sections";
  host.id = "radar-sections";
  const supp = document.getElementById("shortlist-suppression");
  if (supp && supp.parentNode === wrap) wrap.insertBefore(host, supp); else wrap.appendChild(host);
  return host;
}
function paHeadHost() {
  let head = document.getElementById("pa-head");
  if (head) return head;
  const host = paListHost();
  if (!host) return null;
  head = document.createElement("div");
  head.className = "pa-head";
  head.id = "pa-head";
  if (host.parentNode) host.parentNode.insertBefore(head, host);
  return head;
}
function paMapHost() {
  let el = document.getElementById("pa-map");
  if (!el) {
    el = document.createElement("div");
    el.className = "pa-map";
    el.id = "pa-map";
  }
  return el;
}
// The A8 fixture: force every row into NOT TRADEABLE so the empty state can be
// read on the real screen (probe-only entry point; the state itself is honest —
// nothing is padded, the sentence names the closest name).
function paFixtureEmpty(on) {
  STATE.paFixtureEmpty = (on !== false);
  try { renderRadar(); } catch (_) { /* never fatal */ }
  return STATE.paFixtureEmpty;
}
try { if (typeof window !== "undefined") { window.paFixtureEmpty = paFixtureEmpty; } } catch (_) {}

// ── A9 · the trigger ladder ────────────────────────────────────────────────
// Full width × 96px canvas. Data = READY + ALMOST rows, x = pastAdr (from
// computeLevels — exported for this, never recomputed). The shaded zones are the
// entry bands for a NORMAL setup tonight (levels.js entryBands → BASE_BANDS plus
// the regime shift), never hard-coded.
function paLadderItems(b) {
  return b.ready.concat(b.almost).map((x) => ({
    sym: x.row.s, row: x.row, lv: x.lv,
    pastAdr: (x.lv && x.lv.pastAdr !== null && x.lv.pastAdr !== undefined && isFinite(x.lv.pastAdr)) ? Number(x.lv.pastAdr) : null,
    grade: (x.row.grade) ? ((typeof x.row.grade === "string") ? x.row.grade : x.row.grade.letter) : null,
    bucket: x.bucket,
  }));
}
function paGradeInk(grade) {
  if (grade === "A") return "#3fbf7f";   // --positive
  if (grade === "B") return "#4cc2ff";   // --accent
  if (grade === "C") return "#f2b84b";   // --caution
  return "#94a3b8";                      // --ink-2 (no grade yet)
}
function paLadderGeometry(cssW, cssH) {
  const padL = 8, padR = 8, axisY = cssH - 26, laneH = 13, top = 16;
  const xOf = (adr) => padL + (cssW - padL - padR) * ((adr - PA_LADDER_X.min) / (PA_LADDER_X.max - PA_LADDER_X.min));
  return { padL, padR, axisY, laneH, top, xOf, w: cssW - padL - padR };
}
function paLadderBands() {
  try {
    if (typeof window.entryBands === "function") {
      // a NORMAL setup: no rvol thrust, no IPO/EP bands — the doc's own reading
      return window.entryBands({}, { regime: paRegimeWord(), riskProfile: STATE.riskProfile, rvol20: null });
    }
  } catch (_) { /* fall through to the doc's base bands below */ }
  return null;
}
function paPaintLadder(b) {
  const host = document.getElementById("pa-ladder");
  if (!host) return null;
  const cv = host.querySelector("canvas.pa-ladder-cv");
  if (!cv || typeof cv.getContext !== "function") return null;
  const items = paLadderItems(b);
  const cssW = Math.max(320, Math.round(cv.clientWidth || host.clientWidth || 900));
  const cssH = PA_LADDER_H;
  const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
  cv.width = Math.round(cssW * dpr);
  cv.height = Math.round(cssH * dpr);
  cv.style.height = cssH + "px";
  const ctx = cv.getContext("2d");
  if (!ctx) return null;
  if (ctx.setTransform) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (ctx.clearRect) ctx.clearRect(0, 0, cssW, cssH);
  const g = paLadderGeometry(cssW, cssH);
  const bands = paLadderBands() || { at: 0.5, extended: 1.5, chase: 3.0, shift: 0, regime: paRegimeWord() };
  const clampX = (adr) => g.xOf(Math.max(PA_LADDER_X.min, Math.min(PA_LADDER_X.max, adr)));
  // 1 · the shaded bands (8% opacity), then their edges
  const zoneDefs = [
    { a: PA_LADDER_X.min, b: 0, label: "needs to rise", ink: "#f0616d" },
    { a: 0, b: bands.at, label: "buy zone", ink: "#3fbf7f" },
    { a: bands.at, b: bands.extended, label: "extended", ink: "#f2b84b" },
    { a: bands.extended, b: bands.chase, label: "chase", ink: "#f2b84b" },
    { a: bands.chase, b: PA_LADDER_X.max, label: "wait", ink: "#94a3b8" },
  ];
  if (ctx.save) ctx.save();
  zoneDefs.forEach((z) => {
    const x1 = clampX(z.a), x2 = clampX(z.b);
    ctx.fillStyle = z.ink;
    ctx.globalAlpha = 0.08;
    ctx.fillRect(x1, g.top, Math.max(1, x2 - x1), g.axisY - g.top);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = "#3f4a5a";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x2, g.top);
    ctx.lineTo(x2, g.axisY);
    ctx.stroke();
    // the zone label, in the 11px ink-3 lane at the top
    ctx.font = "11px ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = "#94a3b8";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const mid = (x1 + x2) / 2;
    if (x2 - x1 > 46 && ctx.fillText) ctx.fillText(z.label, Math.max(x1 + 24, Math.min(cssW - 24, mid)), 3);
  });
  if (ctx.restore) ctx.restore();
  // 2 · the axis
  ctx.strokeStyle = "#3f4a5a";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(g.padL, g.axisY);
  ctx.lineTo(cssW - g.padR, g.axisY);
  ctx.stroke();
  ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
  ctx.fillStyle = "#64748b";
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  for (let v = PA_LADDER_X.min; v <= PA_LADDER_X.max; v++) {
    const x = g.xOf(v);
    ctx.beginPath();
    ctx.moveTo(x, g.axisY);
    ctx.lineTo(x, g.axisY + 4);
    ctx.stroke();
    if (ctx.fillText) ctx.fillText(String(v), x, g.axisY + 5);
  }
  // 3 · the dots (10px circles, 1px --bg outline) + the greedy 3/3 label lanes
  const lanes = { above: [0, 0, 0], below: [0, 0, 0] };
  const dots = [], labels = [], hidden = [];
  const laneW = 64;                      // a label's slot (symbol at 11px/700)
  const focus = (typeof paFocusSet === "function") ? paFocusSet() : new Set();
  items.forEach((it) => {
    if (it.pastAdr === null) return;
    const adr = it.pastAdr;
    const clamped = Math.max(PA_LADDER_X.min, Math.min(PA_LADDER_X.max, adr));
    const x = g.xOf(clamped);
    const y = g.axisY - 14;
    const out = (adr < PA_LADDER_X.min || adr > PA_LADDER_X.max);
    const dot = { sym: it.sym, pastAdr: adr, x: x, y: y, out: out, grade: it.grade, labelled: focus.has(it.sym) };
    dots.push(dot);
    // F4: only Focus Zone names (at most 8) carry a label. Everyone else is a
    // 4px dot at 35% opacity, revealed on hover.
    if (!dot.labelled) {
      ctx.save();
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      ctx.fillStyle = paGradeInk(it.grade);
      ctx.arc(x, y, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      return;
    }
    // label: greedy, 3 lanes above then 3 below; no lane fits → hidden until hover
    let placed = null;
    const tryLane = (dir) => {
      const arr = dir === "above" ? lanes.above : lanes.below;
      for (let i = 0; i < arr.length; i++) {
        if (Math.abs(arr[i] - x) >= laneW) {
          const y2 = dir === "above" ? g.axisY - 34 - i * g.laneH : g.axisY + 22 + i * g.laneH;
          if (y2 > g.top - 4 && y2 < cssH - 8) { arr[i] = x; return y2; }
        }
      }
      return null;
    };
    placed = tryLane("above");
    if (placed === null) placed = tryLane("below");
    if (placed === null) { hidden.push(it.sym); }
    else {
      labels.push({ sym: it.sym, x: x, y: placed, w: laneW, dir: placed < g.axisY ? "above" : "below" });
    }
    // the dot
    ctx.beginPath();
    ctx.fillStyle = paGradeInk(it.grade);
    ctx.arc(x, y, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#0b1118";         // --bg
    ctx.lineWidth = 1;
    ctx.stroke();
    if (out) {
      // outside the axis: a 6px edge arrow points at the hidden direction
      const right = adr > PA_LADDER_X.max;
      const ax = right ? cssW - 8 : 8;
      ctx.fillStyle = paGradeInk(it.grade);
      ctx.beginPath();
      if (right) { ctx.moveTo(ax, y); ctx.lineTo(ax - 6, y - 4); ctx.lineTo(ax - 6, y + 4); }
      else { ctx.moveTo(ax, y); ctx.lineTo(ax + 6, y - 4); ctx.lineTo(ax + 6, y + 4); }
      ctx.closePath();
      ctx.fill();
    }
  });
  // 4 · the labels (11px/700) + the leader ticks
  ctx.font = "700 11px ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif";
  ctx.fillStyle = "#cbd5e1";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  labels.forEach((L) => {
    if (ctx.fillText) ctx.fillText(L.sym, L.x, L.y);
  });
  // 5 · the caption
  const cap = document.getElementById("pa-ladder-cap");
  if (cap) {
    const wordsNow = (function () { try { return SC_IS_BEGINNER(STATE.mode); } catch (_) { return false; } })();
    const unit = wordsNow ? "normal days' moves" : "ADR";
    const bandsTxt = `${bands.at} · ${bands.extended} · ${bands.chase} ${unit}`;
    cap.textContent = `Zones shown for a normal setup in a ${paRegimeWord() || "—"} tape (band edges ${bandsTxt}, shift ${bands.shift >= 0 ? "+" : ""}${bands.shift}); each dot is coloured by its own zone rule.`;
  }
  // 6 · the read-back the probe compares (dot x vs scale(pastAdr), 1px)
  const out = {
    items: items.length, dots: dots.length, hidden: hidden.length,
    bands: { at: bands.at, extended: bands.extended, chase: bands.chase, shift: bands.shift, regime: bands.regime },
    axis: PA_LADDER_X, cssW: cssW, cssH: cssH,
    geometry: { padL: g.padL, padR: g.padR, axisY: g.axisY },
    dots: dots, labels: labels,
  };
  try { window.__PA_LADDER = out; } catch (_) {}
  try { cv.setAttribute("data-dots", String(dots.length)); } catch (_) {}
  return out;
}
// The first paint: the dots drop from the top edge on `smooth`, 20ms apart
// (skipped entirely under reduced motion — the values never move, R4).
function paLadderDrop() {
  const host = document.getElementById("pa-ladder");
  if (!host) return false;
  const cv = host.querySelector("canvas.pa-ladder-cv");
  if (!cv) return false;
  let reduced = false;
  try { reduced = !!(window.SatMapsMotion && window.SatMapsMotion.prefersReducedMotion && window.SatMapsMotion.prefersReducedMotion()); } catch (_) { reduced = false; }
  if (reduced) return false;
  try {
    if (typeof cv.animate === "function") {
      cv.animate([{ transform: "translateY(-14px)" }, { transform: "none" }], { duration: 220, easing: "ease-out", fill: "none" });
      return true;
    }
  } catch (_) { /* the animation is never fatal */ }
  return false;
}

// ── A10 · the portfolio heat bar ───────────────────────────────────────────
function paHeatModel(b) {
  const api = paApi();
  if (!api || typeof api.portfolioHeat !== "function") return null;
  const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
  const heat = api.portfolioHeat(b.ready, settings);
  heat.text = api.portfolioHeatText(heat);
  return heat;
}
function paHeatHtml(heat) {
  if (!heat) return "";
  const text = `<div class="pa-heat-text"${copyAttr("pa-heat-text")}>${htmlEscape(heat.text)}${heat.over ? ` <span class="pa-heat-over-note">over your ${heat.maxOpenRisk}% cap — take the top ${heat.k} only</span>` : ""}</div>`;
  if (!heat.capitalSet) return `<div class="pa-heat" id="pa-heat"${copyAttr("pa-heat")}>${text}</div>`;
  const total = heat.maxOpenRisk || 1;
  const segs = heat.segments.map((seg) => {
    const w = Math.min(100, (seg.pct / total) * 100);
    return `<span class="pa-heat-seg" data-grade="${seg.grade || "none"}" style="width:${w.toFixed(3)}%" title="${htmlEscape(`${seg.sym}: ₹${Math.round(seg.riskRupees).toLocaleString("en-IN")} at risk (${seg.pct.toFixed(2)}% of the account)`)}"></span>`;
  }).join("");
  const overW = heat.over ? Math.min(100, ((heat.heatPct - total) / total) * 100) : 0;
  return `<div class="pa-heat" id="pa-heat"${copyAttr("pa-heat")}>${text}` +
    `<div class="pa-heat-bar" role="img" aria-label="${htmlEscape(heat.text)}" title="${htmlEscape(heat.text)}">${segs}` +
    (overW > 0 ? `<span class="pa-heat-over" style="width:${overW.toFixed(3)}%" title="${htmlEscape(`over your ${heat.maxOpenRisk}% cap — take the top ${heat.k} only`)}"></span>` : "") +
    `</div></div>`;
}

// ── A13 · the strength map ─────────────────────────────────────────────────
function paFocusSet() {
  const set = new Set();
  try {
    const zone = fzZoneNow(allActiveRows());
    ((zone && zone.names) || []).slice(0, 8).forEach((m) => { if (m && m.sym) set.add(m.sym); });
  } catch (_) { /* an empty set just means no labels */ }
  return set;
}
function paMapItems(b) {
  const out = { dots: [], without: 0, items: 0 };
  b.ready.concat(b.almost).forEach((x) => {
    out.items += 1;
    const rs63 = (x.row && x.row.rs63Pctile !== null && x.row.rs63Pctile !== undefined && isFinite(x.row.rs63Pctile)) ? Number(x.row.rs63Pctile) : null;
    const rs20 = (x.row && x.row.rs20Pctile !== null && x.row.rs20Pctile !== undefined && isFinite(x.row.rs20Pctile)) ? Number(x.row.rs20Pctile) : null;
    if (rs63 === null || rs20 === null) { out.without += 1; return; }
    const dy = Math.max(-50, Math.min(50, rs20 - rs63));
    out.dots.push({ sym: x.row.s, rs63Pctile: rs63, rs20Pctile: rs20, dy: dy, grade: (x.row.grade) ? ((typeof x.row.grade === "string") ? x.row.grade : x.row.grade.letter) : null });
  });
  return out;
}
function paPaintMap(b) {
  const host = document.getElementById("pa-map");
  if (!host) return null;
  const cv = host.querySelector("canvas.pa-map-cv");
  if (!cv || typeof cv.getContext !== "function") return null;
  const S = PA_MAP_SIZE;
  const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
  cv.width = Math.round(S * dpr);
  cv.height = Math.round(S * dpr);
  const ctx = cv.getContext("2d");
  if (!ctx) return null;
  if (ctx.setTransform) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  if (ctx.clearRect) ctx.clearRect(0, 0, S, S);
  const pad = 22;
  const xOf = (v) => pad + (S - pad * 2) * (Math.max(0, Math.min(100, v)) / 100);
  const yOf = (dy) => pad + (S - pad * 2) * ((50 - Math.max(-50, Math.min(50, dy))) / 100);
  ctx.strokeStyle = "#3f4a5a";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(xOf(50), pad);
  ctx.lineTo(xOf(50), S - pad);
  ctx.moveTo(pad, yOf(0));
  ctx.lineTo(S - pad, yOf(0));
  ctx.stroke();
  const model = paMapItems(b);
  const focus = paFocusSet();
  const labels = [];
  model.dots.forEach((d) => {
    const x = xOf(d.rs63Pctile), y = yOf(d.dy);
    const labelled = focus.has(d.sym);
    if (!labelled) {
      ctx.save();
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      ctx.fillStyle = paGradeInk(d.grade);
      ctx.arc(x, y, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
      return;
    }
    ctx.beginPath();
    ctx.fillStyle = paGradeInk(d.grade);
    ctx.arc(x, y, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#0b1118";
    ctx.lineWidth = 1;
    ctx.stroke();
    labels.push({ sym: d.sym, x: x, y: y, w: 58 });
  });
  // 0 label overlaps: the greedy 3 lanes each side, the rest stay hover-only
  const lanes = { above: [0, 0, 0], below: [0, 0, 0] };
  const drawn = [], hidden = [];
  labels.forEach((L) => {
    let placed = null;
    const tryLane = (dir) => {
      const arr = dir === "above" ? lanes.above : lanes.below;
      for (let i = 0; i < arr.length; i++) {
        if (Math.abs(arr[i] - L.x) >= L.w) {
          const y2 = dir === "above" ? L.y - 12 - i * 12 : L.y + 12 + i * 12;
          if (y2 > 12 && y2 < S - 12) { arr[i] = L.x; return y2; }
        }
      }
      return null;
    };
    placed = tryLane("above");
    if (placed === null) placed = tryLane("below");
    if (placed === null) { hidden.push(L.sym); return; }
    drawn.push({ sym: L.sym, x: L.x, y: placed, w: L.w });
  });
  ctx.font = "700 11px ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif";
  ctx.fillStyle = "#cbd5e1";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  drawn.forEach((L) => { if (ctx.fillText) ctx.fillText(L.sym, L.x, L.y); });
  const cap = document.getElementById("pa-map-cap");
  if (cap) cap.textContent = model.without ? `${model.without} without RS data` : `${model.dots.length} names on the quadrant`;
  const out = { size: S, pad: pad, items: model.items, dots: model.dots, drawn: drawn, hidden: hidden, without: model.without };
  try { window.__PA_MAP = out; } catch (_) {}
  return out;
}

// ── the list: three buckets, rendered into #radar-sections ─────────────────
// READY rows are COLLAPSED by default (click/Enter expands the A4 sentence +
// the mini chart); ALMOST rows stay one line; NOT TRADEABLE is one collapsed
// line until [show]. At most
// PA_MAX_ROWS rows are visible before `show more` (never a silent cut).
function paBucketHeadHtml(key, n, note) {
  const titles = { ready: "Ready", almost: "Almost ready", hidden: "Not available" };
  const counts = { ready: "pa-sec-ready", almost: "pa-sec-almost", hidden: "pa-sec-hidden" };
  return `<div class="pa-bucket-head" role="button" tabindex="0" aria-expanded="false"${copyAttr(counts[key])}>` +
    `<span class="pa-caret" aria-hidden="true">\u25be</span>` +
    `<span class="pa-bname">${titles[key]}</span>` +
    `<span class="pa-bcount num">${n}</span>` +
    `<span class="pa-bnote">${htmlEscape(note || "")}</span></div>`;
}
function paCollapsedLine(b) {
  const parts = [];
  if (b.why.settings.length) parts.push(`${b.why.settings.length} withheld because a Settings input is invalid`);
  if (b.why.thin.length) parts.push(`${b.why.thin.length} with traded value too low for a position`);
  if (b.why.wide.length) parts.push(`${b.why.wide.length} with a stop wider than the allowed limit`);
  if (b.why.chase.length) parts.push(`${b.why.chase.length} priced too far past entry`);
  if (b.why.hard.length) parts.push(`${b.why.hard.length} blocked by a market trading restriction`);
  if (b.why.risk.length) parts.push(`${b.why.risk.length} with no position size under risk or cost rules`);
  if (b.why.other.length) parts.push(`${b.why.other.length} reason unavailable`);
  return `${b.hidden.length} plans not available — ${parts.join(" · ") || "no plans can be shown"}`;
}
function renderSetupsBuckets(rows) {
  const out = { sections: 0, rows: 0, hidden: 0, symbols: [], counts: [] };
  const b = paBuckets(rows);
  STATE.paBucketsRows = (rows || []).slice(0);
  const head = paHeadHost();
  const host = paListHost();
  if (!host) return out;
  const grid = document.querySelector("#radarwrap .radar-grid");
  if (grid) grid.style.display = "none";
  // the legend strip (A5) is removed from the screen, not just hidden from CSS
  try {
    document.querySelectorAll("#radarwrap .tl-legend, #radarwrap .rc-legend, #radarwrap .badge-legend").forEach((el) => {
      if (el.parentNode) el.parentNode.removeChild(el);
    });
  } catch (_) { /* the removal is never fatal */ }
  if (!STATE.paOpen) STATE.paOpen = { ready: true, almost: true, hidden: false };
  if (!STATE.paShown) STATE.paShown = {};
  const changed = paChanged();
  // K4: `heat` and `mapAt` were the heat bar's model and the strength map's
  // width probe. Neither block is emitted any more, so both locals are removed
  // rather than left dangling (paHeatModel is still used elsewhere - the drawer
  // and the guardrail calculator read the same model).
  // ── the head: summary + chips ONLY (Desk V2 K4, Step 1) ──────────────────
  // K4 deletes three blocks from this header: the TRIGGER LADDER (#pa-ladder), the
  // STRENGTH MAP (#pa-map) and the portfolio HEAT BAR. The draw functions
  // (paLadderCanvas / paMapCanvas / paHeatHtml) are KEPT, not deleted: the
  // guardrail calculator and the drawer still read the same models, and the spec
  // asks for these off the radar list, not out of the codebase.
  if (head) {
    const summaryHtml = `<div class="pa-summary" id="pa-summary"${copyAttr("pa-summary")}>` +
      `<span class="pa-summary-text"${copyAttr("pa-summary-line")}>${htmlEscape(paSummaryText(b))}</span>` +
      `<span class="pa-chips">` +
        // item 10: when the prior-session comparison is unavailable, say so
        // instead of asserting every name is new (the "+437 new tonight" defect).
        (changed.priorAvailable
          ? `<button type="button" class="pa-chip-btn${STATE.paFilter === "new" ? " on" : ""}" id="pa-chip-new"${copyAttr("pa-chip-new")}>+${changed.isNew} new tonight</button>`
          : `<span class="pa-chip-note muted" title="No prior-session snapshot to compare tonight's setups against">new vs carried: unavailable (no prior-session snapshot)</span>`) +
        `<button type="button" class="pa-chip-btn${STATE.paFilter === "dropped" ? " on" : ""}" id="pa-chip-dropped"${copyAttr("pa-chip-dropped")}>−${changed.dropped} dropped</button>` +
      `</span></div>`;
    // K4: ladderHtml and mapHtml are no longer emitted here.
    const body = summaryHtml;
    head.className = "pa-head";
    head.innerHTML = `<div class="pa-head-main">${body}</div>`;
  }
  // ── the list ─────────────────────────────────────────────────────────────
  host.innerHTML = "";
  const addSection = (key, recs, opts) => {
    const o = opts || {};
    const sec = document.createElement("div");
    sec.className = "pa-bucket pa-bucket-" + key;
    sec.setAttribute("data-bucket", key);
    const open = !!STATE.paOpen[key];
    sec.innerHTML = paBucketHeadHtml(key, recs.length, o.note) + `<div class="pa-bucket-body"${open ? "" : " hidden"}><div class="pa-bucket-list"></div></div>`;
    host.appendChild(sec);
    const list = sec.querySelector(".pa-bucket-list");
    const shown = (STATE.paShown[key] === undefined) ? PA_MAX_ROWS : STATE.paShown[key];
    recs.forEach((x, i) => {
      const el = makeCandRow(x.row, { mode: STATE.mode, rank: i + 1, paint: i < shown, bucket: x.bucket });
      if (!el) return;
      el.setAttribute("data-bucket", key);
      if (i >= shown) el.classList.add("cr-hidden");
      list.appendChild(el);
      try { applyExplain(el); } catch (_) { /* copy is never fatal */ }
      // READY rows render COLLAPSED by default (fix: 231 expanded rows made the
      // list 9,849px tall); the row's own click / Enter still expands it via
      // candRowToggle in card.js.
      out.symbols.push(x.row.s);
      out.rows += 1;
      if (i >= shown) out.hidden += 1;
    });
    if (recs.length > PA_MAX_ROWS) {
      const hidden = Math.max(0, recs.length - shown);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cr-more";
      btn.textContent = hidden > 0 ? `show more (+${hidden})` : "show fewer";
      try {
        const t = explain("cr-more");
        if (t) { btn.setAttribute("data-explain", "cr-more"); btn.setAttribute("aria-describedby", "exp-cr-more"); btn.title = t; }
      } catch (_) { /* copy is never fatal */ }
      btn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        const cur = (STATE.paShown[key] === undefined) ? PA_MAX_ROWS : STATE.paShown[key];
        STATE.paShown[key] = (recs.length - cur > 0) ? (cur + PA_MAX_ROWS) : PA_MAX_ROWS;
        renderRadar();
      });
      list.appendChild(btn);
    }
    const headEl = sec.querySelector(".pa-bucket-head");
    const toggle = () => { STATE.paOpen[key] = !STATE.paOpen[key]; renderRadar(); };
    if (headEl) {
      headEl.setAttribute("aria-expanded", open ? "true" : "false");
      headEl.addEventListener("click", toggle);
      headEl.addEventListener("keydown", (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(); } });
    }
    out.sections += 1;
    out.counts.push({ key: key, head: recs.length, rows: sec.querySelectorAll(".cand-row").length });
  };
  // A8: an empty READY bucket says so in words (never padded to fill the space)
  const selectedTab = STATE.radarTab || "ready";
  const tabBucket = selectedTab === "not-tradeable" ? "hidden" : selectedTab;
  if (tabBucket === "ready" || selectedTab === "watch") addSection("ready", b.ready, { note: "" });
  if (!b.ready.length && tabBucket === "ready") {
    const note = document.createElement("div");
    note.className = "pa-empty";
    note.id = "pa-empty";
    note.setAttribute("data-explain", "pa-empty");
    try { applyExplainKey(note, "pa-empty"); } catch (_) {}
    note.textContent = paEmptyText(b);
    const sec = host.querySelector(".pa-bucket-ready .pa-bucket-body") || host;
    sec.appendChild(note);
  }
  if(tabBucket === "almost" || selectedTab === "watch")addSection("almost", b.almost, { note: b.almost.length ? "" : "nothing waiting on a trigger tonight" });
  if(tabBucket === "hidden" || selectedTab === "watch")addSection("hidden", b.hidden, { note: b.hidden.length ? paCollapsedLine(b) : "nothing hidden tonight" });
  // ── the paint passes (after the hosts exist) ──────────────────────────────
  try { paPaintLadder(b); } catch (_) { /* the ladder is never fatal */ }
  try { paPaintMap(b); } catch (_) { /* the map is never fatal */ }
  try { paLadderDrop(); } catch (_) { /* the drop is never fatal */ }
  // A12: clicking a chip filters the list to those names (the chips themselves
  // are rebuilt on every render, so the handlers are bound here, once, on the
  // freshly created nodes).
  const chipNew = document.getElementById("pa-chip-new");
  if (chipNew) chipNew.addEventListener("click", () => { STATE.paFilter = (STATE.paFilter === "new") ? null : "new"; renderRadar(); });
  const chipDrop = document.getElementById("pa-chip-dropped");
  if (chipDrop) chipDrop.addEventListener("click", () => { STATE.paFilter = (STATE.paFilter === "dropped") ? null : "dropped"; renderRadar(); });
  // the probe's read-back: counts + the summary numbers, one object
  out.totalHidden = out.hidden;
  try {
    window.__PA_BUCKETS = {
      ready: b.ready.length, almost: b.almost.length, hidden: b.hidden.length,
      why: { thin: b.why.thin.length, wide: b.why.wide.length, chase: b.why.chase.length, hard: b.why.hard.length },
      dupes: b.dupes, unique: b.unique, total: b.total,
      summary: paSummaryText(b),
      changed: changed, filter: STATE.paFilter || null,
      heat: paHeatModel(b), regime: paRegimeWord(),
      readySyms: b.ready.map((x) => x.row.s), almostSyms: b.almost.map((x) => x.row.s), hiddenSyms: b.hidden.map((x) => x.row.s),
    };
  } catch (_) { /* the read-back is never fatal */ }
  return out;
}

// ============================================================================
// PART K — THE FOCUS ZONE SURFACE (P3-05). The zone is the FIRST thing on the
// Setups screen (above the family sections) and it REPLACES the shortlist grid
// in the Beginner Tonight step. All rules/numbers come from ui/js/card.js
// (window.SatMapsFZ) — this block only puts them on screen and wires the four
// footer controls; it computes nothing.
// ============================================================================
function fzApi() {
  try { return (typeof window !== "undefined" && window.SatMapsFZ) ? window.SatMapsFZ : null; } catch (_) { return null; }
}
function fzSkipped() {
  if (!STATE.fzSkipped) STATE.fzSkipped = {};
  return STATE.fzSkipped;
}
// The zone for tonight's payload. Rows = every active row (the search filter
// never empties the zone — it is a market read, not a filtered list).
function fzZoneNow(rows) {
  const api = fzApi();
  if (!api) return null;
  try {
    const reg = (typeof DATA !== "undefined" && DATA && DATA.regime) ? DATA.regime.regime : null;
    const zone = api.fzZone(rows || allActiveRows(), reg, {});
    // `N more forming — show` reveals the members behind the cap (K4)
    if (STATE.fzShowAll && zone.members && zone.members.length > zone.names.length) {
      zone.names = zone.members.slice(0);
      zone.more = 0;
    }
    const skip = fzSkipped();
    zone.names = zone.names.filter((m) => !skip[m.sym]);
    zone.names.forEach((m, i) => { m.rank = i + 1; });
    return zone;
  } catch (e) { return null; }
}
function fzToggleWatch(sym) {
  if (!sym) return;
  if (!STATE.watchlist) STATE.watchlist = [];
  const idx = STATE.watchlist.indexOf(sym);
  if (idx >= 0) STATE.watchlist.splice(idx, 1); else STATE.watchlist.push(sym);
  try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch (e) {}
}
function fzCopyText(text) {
  try {
    if (navigator && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text);
      return true;
    }
  } catch (e) { /* clipboard unavailable — the button never throws */ }
  return false;
}
function fzInZoneDay(sym, row) {
  // "in zone: day N" — N from the payload's own zone record: the builder logs one
  // row per (date, sym) and stamps row.fz.zoneDay (the number of logged sessions
  // for this name, tonight included). A name with no record reads day 1.
  try {
    const z = row && row.fz ? row.fz : null;
    if (z && typeof z.zoneDay === "number" && z.zoneDay > 0) return z.zoneDay;
    const rec = DATA.fzZone || null;
    if (rec && Array.isArray(rec.days) && typeof rec.days[sym] === "number") return rec.days[sym];
  } catch (e) { /* fall through to day 1 */ }
  return 1;
}
function fzZoneHeadHtml(zone) {
  const api = fzApi();
  const n = (zone.names || []).length;
  const header = api ? api.fzZoneHeader(DATA.fzZone || {}) : "";
  const cap = zone.cap;
  const reg = zone.regime || "—";
  const more = zone.more > 0
    ? `<span class="fz-more-line">${zone.more} more forming — <button type="button" class="fz-link" id="fz-show-more">show</button></span>`
    : "";
  return `<div class="fz-head"${explainAttrs("fz-zone-head")}>` +
    `<span class="fz-head-title">Focus Zone — tonight</span>` +
    `<span class="fz-head-cap num">${n}/${cap} names · regime ${reg}</span>` +
    (header ? `<span class="fz-head-rec"${explainAttrs("fz-zone-record")}>${htmlEscape(header)}</span>` : "") +
    `</div>` + more;
}
function fzCardsHtml(zone) {
  const api = fzApi();
  if (!api) return "";
  if (!(zone.names || []).length) {
    return `<div class="fz-empty"${explainAttrs("fz-empty")}>${htmlEscape(api.fzEmptyLine(zone))}</div>`;
  }
  return zone.names.map((m) => api.fzCardHtml(m, { regime: zone.regime, inZoneDay: fzInZoneDay(m.sym, m.row) })).join("");
}
function fzWireCards(host, zone) {
  const api = fzApi();
  if (!host || !api) return;
  host.querySelectorAll(".fz-card").forEach((card) => {
    const sym = card.getAttribute("data-sym");
    const entry = (zone.names || []).find((m) => m.sym === sym);
    if (!entry) return;
    try {
      // the decision board's chart: 160px, the base shaded, today's candle marked
      mountMiniCandles(card, entry.row, api.fzCardChartOpts ? api.fzCardChartOpts(entry) : undefined);
    } catch (_) { /* a chart is never fatal */ }
    // [Inspect plan] toggles the expansion (the alerts / sizing / exits live there)
    const inspect = card.querySelector("[data-fz-inspect]");
    if (inspect) {
      inspect.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        const plan = card.querySelector(".fz-plan");
        if (!plan) return;
        const open = !plan.hasAttribute("hidden");
        if (open) plan.setAttribute("hidden", "");
        else plan.removeAttribute("hidden");
        inspect.setAttribute("aria-expanded", open ? "false" : "true");
        inspect.textContent = open ? "Inspect plan" : "Hide plan";
      });
    }
    // a brief state-change animation only (never blinking; static under reduced
    // motion — the CSS animation is inside a prefers-reduced-motion guard)
    try {
      if (!STATE.fzStateSeen) STATE.fzStateSeen = {};
      const st = card.getAttribute("data-state") || "";
      const prev = STATE.fzStateSeen[sym];
      if (prev !== undefined && prev !== st) {
        card.classList.add("fz-state-changed");
        setTimeout(() => { try { card.classList.remove("fz-state-changed"); } catch (_) {} }, 700);
      }
      STATE.fzStateSeen[sym] = st;
    } catch (_) { /* the animation is never fatal */ }
    card.querySelectorAll(".fz-btn").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        if (ev && ev.stopPropagation) ev.stopPropagation();
        if (btn.getAttribute("data-fz-copy") === "plan") {
          fzCopyText(api.fzCopyPlanText(entry, { regime: zone.regime }));
          btn.textContent = "Copied ✓";
          setTimeout(() => { btn.textContent = "Copy plan"; }, 1200);
        } else if (btn.getAttribute("data-fz-copy") === "alerts") {
          fzCopyText(api.fzCopyAlertsText(entry));
          btn.textContent = "Copied ✓";
          setTimeout(() => { btn.textContent = "Copy alerts"; }, 1200);
        } else if (btn.getAttribute("data-fz-watch") === "1") {
          fzToggleWatch(sym);
          btn.textContent = (STATE.watchlist || []).indexOf(sym) >= 0 ? "Watching ✓" : "Watch";
        } else if (btn.getAttribute("data-fz-skip") === "1") {
          fzSkipped()[sym] = true;
          if (STATE.view === "radar") renderRadar(); else renderS1();
        }
      });
    });
  });
}
// The zone block for the Setups screen: created in its shell position (above
// #radar-sections) when the shell does not carry it yet.
function renderFocusZone(rows) {
  const wrap = document.getElementById("radarwrap");
  if (!wrap) return null;
  let host = document.getElementById("fz-zone");
  if (!host) {
    host = document.createElement("div");
    host.className = "fz-zone";
    host.id = "fz-zone";
    const secs = document.getElementById("radar-sections");
    if (secs && secs.parentNode === wrap) wrap.insertBefore(host, secs);
    else wrap.insertBefore(host, wrap.firstChild);
  }
  const zone = fzZoneNow(rows);
  if (!zone) { host.innerHTML = ""; return null; }
  const api = fzApi();
  const strip = api ? api.fzStrip(zone) : "";
  host.innerHTML = fzZoneHeadHtml(zone) +
    (strip ? `<div class="fz-strip"${explainAttrs("fz-strip")}>${htmlEscape(strip)}</div>` : "") +
    `<div class="fz-cards">${fzCardsHtml(zone)}</div>`;
  const showMore = document.getElementById("fz-show-more");
  if (showMore) showMore.addEventListener("click", () => { STATE.fzShowAll = true; renderRadar(); });
  fzWireCards(host, zone);
  // The zone is the first block under the pulse. The new-listings strip stays
  // on this screen, immediately after the zone, so it does not sit above it.
  try {
    const nl = document.getElementById("nl-strip");
    if (nl && nl.parentNode === host.parentNode && host.nextSibling !== nl) {
      host.parentNode.insertBefore(nl, host.nextSibling);
    }
  } catch (_) { /* the strip's position is never fatal */ }
  try { applyExplain(host); } catch (_) {}
  return zone;
}

function getActiveThemeList() {
  if (STATE.matrixGrain === "sector") return DATA.sectorThemes || [];
  if (STATE.matrixGrain === "sub") return DATA.themes || [];
  return DATA.industryThemes || [];
}

function defaultMatrixSortAsc(sortKey) {
  // Rank #1 is strongest; categorical labels and rank use ascending defaults,
  // while return, breadth, setup and turnover metrics are largest-first.
  return sortKey === "rankRs63" || sortKey === "name" || sortKey === "stateToken";
}

function matrixCompare(a, b, sortKey, asc) {
  let va = a && a[sortKey];
  let vb = b && b[sortKey];
  if (sortKey === "turnoverCr") {
    va = a && (a.turnoverCr !== undefined ? a.turnoverCr : a.adtvSum);
    vb = b && (b.turnoverCr !== undefined ? b.turnoverCr : b.adtvSum);
  }
  const missing = (v) => v === null || v === undefined || (typeof v === "number" && !Number.isFinite(v));
  const aMissing = missing(va), bMissing = missing(vb);
  if (aMissing || bMissing) return aMissing === bMissing ? 0 : (aMissing ? 1 : -1);
  if (typeof va === "string") {
    const cmp = va.localeCompare(vb);
    return asc ? cmp : -cmp;
  }
  return asc ? (va - vb) : (vb - va);
}

function matrixVisibleThemes() {
  const query = String(STATE.matrixQuery || STATE.search || "").toLowerCase();
  return getActiveThemeList().filter(t => {
    if (STATE.sector && (STATE.matrixGrain === "sector" ? t.name !== STATE.sector : t.sector && t.sector !== STATE.sector)) return false;
    return !query || String(t.name || "").toLowerCase().includes(query) || String(t.sector || "").toLowerCase().includes(query);
  }).sort((a,b) => matrixCompare(a,b,STATE.matrixSort || "rankRs63",STATE.matrixSortAsc) || String(a.name).localeCompare(String(b.name)));
}

function renderMatrix() {
  /* DEC-113 / S-14c (2026-10-10). Themes now has its own host (#themeswrap) and its
   * own tbody (#themes-tbody). One renderer fills both: the row maths is identical and
   * a second renderer would be two implementations to keep in step. `screen` picks the
   * host and which columns a row prints, so the two routes stop being byte-identical.
   * Presentation only - no membership, ranking or number changes. */
  const screen = document.documentElement.dataset.screen;
  const isThemes = screen === "themes";
  const tbody = document.getElementById(isThemes ? "themes-tbody" : "matrix-tbody");
  if (!tbody) return;
  tbody.innerHTML = "";

  const allThemes = getActiveThemeList();
  const list = matrixVisibleThemes();
  const matrixOnly = screen === "matrix" || screen === "themes";
  const bump = document.getElementById("matrix-rank-bump");
  if (bump) bump.hidden = screen === "matrix";
  const dir = document.getElementById("matrix-direction");
  if (dir) dir.value = STATE.matrixSortAsc ? "asc" : "desc";
  document.querySelectorAll("#matrixtable th[data-sort]").forEach(th => {
    th.tabIndex = 0;
    th.setAttribute("aria-sort",th.dataset.sort === STATE.matrixSort ? (STATE.matrixSortAsc ? "ascending" : "descending") : "none");
  });

  // Sort
  const sortKey = STATE.matrixSort || "rankRs63";
  const asc = (typeof STATE.matrixSortAsc === "boolean") ? STATE.matrixSortAsc : defaultMatrixSortAsc(sortKey);
  list.sort((a, b) => matrixCompare(a, b, sortKey, asc));

  const bumpHost = document.getElementById("matrix-rank-bump");
  if (bumpHost) {
    bumpHost.innerHTML = "";
    const bumpGrain = STATE.matrixGrain === "sub" ? "sub_industry" : STATE.matrixGrain;
    bumpHost.appendChild(paintThemeWindowBump(list, bumpGrain, null, true));
  }

  const countEl = document.getElementById("matrix-summary-count");
  if (countEl) {
    countEl.textContent = `Showing ${list.length} of ${allThemes.length} ${STATE.matrixGrain} themes · older movement label and 5-session rank change are provisional`;
  }

  // Sync grain buttons .on class
  document.querySelectorAll(".grain-btn").forEach((btn) => {
    btn.classList.toggle("on", btn.dataset.grain === STATE.matrixGrain);
  });
  // Sync sort select
  const sortSel = document.getElementById("matrix-sort-field");
  if (sortSel && sortSel.value !== STATE.matrixSort) {
    sortSel.value = STATE.matrixSort;
  }

  for (const t of list) {
    const tr = document.createElement("tr");
    tr.dataset.themeName = String(t.name || "");
    if (STATE.industry && t.name === STATE.industry) tr.className = "selected";

    // 5D rank delta badge
    let rkDeltaHtml = '<span class="rk-flat" title="Older rank change over 5 sessions; provisional and not checked over time.">—</span>';
    if (t.rankDelta5d !== null && t.rankDelta5d !== undefined) {
      if (t.rankDelta5d > 0) {
        rkDeltaHtml = `<span class="rk-up" title="Older rank change over 5 sessions; provisional and not checked over time.">▲+${t.rankDelta5d}</span>`;
      } else if (t.rankDelta5d < 0) {
        rkDeltaHtml = `<span class="rk-down" title="Older rank change over 5 sessions; provisional and not checked over time.">▼${t.rankDelta5d}</span>`;
      } else {
        rkDeltaHtml = `<span class="rk-flat" title="Older rank change over 5 sessions; provisional and not checked over time.">0</span>`;
      }
    }

    // State token badge
    let stateBadgeHtml = '<span class="state-NEUTRAL" title="Older movement label; provisional, and its persistence is not checked.">—</span>';
    if (t.stateToken && t.stateToken !== "—") {
      const movementWords = { ACCEL: "improving", FADE: "fading", DETER: "declining", PERSIST: "persistent", NEUTRAL: "flat" };
      const rawToken = String(t.stateToken);
      const movement = movementWords[rawToken] || rawToken;
      stateBadgeHtml = `<span class="state-badge state-${rawToken}" title="Saved movement label ${htmlEscape(rawToken)}; provisional, and its persistence is not checked.">${htmlEscape(movement)}</span>`;
    }

    // Relative returns formatted with class
    const fmtRel = (val) => {
      if (val === null || val === undefined || !isFinite(val)) return '<span class="muted">—</span>';
      const s = (val >= 0 ? "+" : "") + val.toFixed(1) + "%";
      const cls = val >= 0 ? "rk-up" : "rk-down";
      return `<span class="${cls}">${s}</span>`;
    };

    // Breadth bar
    const bVal = t.breadth == null || !Number.isFinite(t.breadth) ? null : Math.round(t.breadth);
    const breadthHtml = bVal === null ? '<span class="muted">Unavailable</span>' : `<div class="breadth-cell" title="Breadth: ${bVal}% advancing">
      <div class="breadth-bar" style="width:${Math.min(100, Math.max(0, bVal))}%;"></div>
      <span class="breadth-txt">${bVal}%</span>
    </div>`;

    // rVol
    const rvolVal = t.medianRvol ?? t.themeRvol;
    const rvolHtml = Number.isFinite(rvolVal) ? `<span class="${rvolVal >= 1.3 ? "rk-up" : ""}">${rvolVal.toFixed(1)}x</span>` : '<span class="muted">Unavailable</span>';

    // ADTV Cr
    const adtvVal = t.turnoverCr ?? t.adtvSum;
    const adtvHtml = Number.isFinite(adtvVal) ? `₹${adtvVal.toFixed(0)}Cr` : 'Unavailable';

    // Setups badge
    let setupHtml = `<span class="muted">0</span>`;
    if (t.setupCount && t.setupCount > 0) {
      setupHtml = `<span class="setup-badge"${explainMark("setup-badge")} title="Click to view ${t.setupCount} setups in Radar">${icon("bolt", 12)} ${t.setupCount}</span>`;
    }

    // Concentration alert
    let concHtml = "";
    if (t.concentration) {
      concHtml = `<span class="conc-warn" title="${t.concentration}">${icon("warning", 12)} ${t.concentration}</span>`;
    }

    // Coverage
    const nEl = t.nEligible !== undefined ? t.nEligible : (t.count || 0);
    const nTot = t.nTotal !== undefined ? t.nTotal : (t.count || 0);
    const covHtml = `<span class="muted">${nEl}/${nTot}</span>`;

    /* Themes is the discovery read: rank, name, the two horizons a trader compares,
       participation, volume, value, setups, coverage. Matrix keeps the full comparator
       with the movement label and 5-session rank change. Same measured values in both -
       only the column set differs, so no number is invented or hidden. */
    tr.innerHTML = isThemes ? `
      <td><span class="rk-badge ${t.rankRs63 <= 10 ? "up" : "flat"}">#${t.rankRs63 || "—"}</span></td>
      <td style="font-weight:600;">
        <span>${t.name}</span>
        ${t.sector && STATE.matrixGrain !== "sector" ? `<span class="muted" style="font-size:var(--fs-micro); margin-left:4px;">(${t.sector})</span>` : ""}
        ${concHtml}
      </td>
      <td>${fmtRel(t.medianRel63d)}</td>
      <td>${fmtRel(t.medianRel5d)}</td>
      <td>${breadthHtml}</td>
      <td>${rvolHtml}</td>
      <td>${adtvHtml}</td>
      <td>${setupHtml}</td>
      <td>${covHtml}</td>
    ` : `
      <td style="font-weight:600;">
        <span class="rk-badge ${t.rankRs63 <= 10 ? "up" : "flat"}">#${t.rankRs63 || "—"}</span>
        <span>${t.name}</span>
        ${t.sector && STATE.matrixGrain !== "sector" ? `<span class="muted" style="font-size:var(--fs-micro); margin-left:4px;">(${t.sector})</span>` : ""}
        ${concHtml}
      </td>
      <td>${stateBadgeHtml}</td>
      <td>${rkDeltaHtml}</td>
      <td>${fmtRel(t.medianRel1d)}</td>
      <td>${fmtRel(t.medianRel5d)}</td>
      <td>${fmtRel(t.medianRel20d)}</td>
      <td>${fmtRel(t.medianRel63d)}</td>
      <td>${breadthHtml}</td>
      <td>${rvolHtml}</td>
      <td>${adtvHtml}</td>
      <td>${setupHtml}</td>
      <td>${covHtml}</td>
    `;

    // Wire setup badge click -> goes to radar view
    const sBadge = tr.querySelector(".setup-badge");
    if (sBadge) {
      sBadge.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (STATE.matrixGrain === "industry") {
          STATE.industry = t.name;
        } else if (STATE.matrixGrain === "sector") {
          STATE.sector = t.name;
          STATE.industry = "";
        }
        STATE.view = "radar";
        document.querySelectorAll(".viewmodes button[data-view]").forEach((b) => b.classList.toggle("on", b.dataset.view === "radar"));
        render();
      });
    }

    tr.tabIndex = 0;
    tr.setAttribute("aria-label", `Inspect ${t.name}`);
    tr.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); tr.click(); } });
    // Selected cohort opens in the existing detail without resetting this table.
    tr.addEventListener("click", () => {
      /* DEC-113 / S-14c: both the Matrix comparator and the Themes discovery table
       * open the SAME existing member drawer, so a row click stops dumping the user
       * on Today (the audit's "row click sends the user to Today" finding). Cohort
       * restore stays with S-41; the selected-member path is preserved here. */
      if (screen === "matrix" || screen === "themes") {
        openThemeDrawer(t.name, STATE.matrixGrain === "sub" ? "sub_industry" : STATE.matrixGrain);
        return;
      }
      if (STATE.matrixGrain === "industry") {
        STATE.industry = (STATE.industry === t.name) ? "" : t.name;
      } else if (STATE.matrixGrain === "sector") {
        STATE.sector = (STATE.sector === t.name) ? "" : t.name;
        STATE.industry = "";
      } else if (STATE.matrixGrain === "sub") {
        STATE.industry = t.ind || "";
        STATE.sector = t.sector || "";
      }
      const selectedTheme = STATE.matrixGrain === "sub" ? !!STATE.industry :
        STATE.matrixGrain === "industry" ? STATE.industry === t.name : STATE.sector === t.name;
      location.hash = selectedTheme && t.name ? `theme=${STATE.matrixGrain}:${encodeURIComponent(t.name)}` : "";
      populateFilters();
      // The legacy Cards renderer lives in #map. Matrix is an Explore-owned
      // screen, so changing STATE.view alone leaves that renderer under a
      // hidden host. Let Explore restore the Today shell before rendering Cards.
      const explore = window.SATMAPS_EXPLORE;
      if (explore && typeof explore.go === "function") explore.go("today");
    });

    tbody.appendChild(tr);
  }
  // A.1: the theme rows' tags (setup badge, rank pills) carry the registry copy.
  applyExplain(tbody);
}

function exportMatrixCsv() {
  const allThemes = matrixVisibleThemes();
  const headers = ["Rank63", "Theme", "Grain", "Sector", "StateToken", "5D_Rank_Delta", "1D_Rel_Pct", "5D_Rel_Pct", "20D_Rel_Pct", "63D_Rel_Pct", "Breadth_Pct", "rVol", "ADTV_Cr", "Setup_Count", "Eligible", "Total", "Concentration"];
  const rows = allThemes.map((t) => [
    t.rankRs63 || "",
    `"${(t.name || "").replace(/"/g, '""')}"`,
    STATE.matrixGrain,
    `"${(t.sector || "").replace(/"/g, '""')}"`,
    t.stateToken || "NEUTRAL",
    t.rankDelta5d !== null && t.rankDelta5d !== undefined ? t.rankDelta5d : "",
    t.medianRel1d !== null && t.medianRel1d !== undefined ? t.medianRel1d : "",
    t.medianRel5d !== null && t.medianRel5d !== undefined ? t.medianRel5d : "",
    t.medianRel20d !== null && t.medianRel20d !== undefined ? t.medianRel20d : "",
    t.medianRel63d !== null && t.medianRel63d !== undefined ? t.medianRel63d : "",
    t.breadth !== null && t.breadth !== undefined ? Math.round(t.breadth) : "",
    Number.isFinite(t.medianRvol ?? t.themeRvol) ? (t.medianRvol ?? t.themeRvol).toFixed(2) : "",
    Number.isFinite(t.turnoverCr ?? t.adtvSum) ? (t.turnoverCr ?? t.adtvSum).toFixed(1) : "",
    t.setupCount || 0,
    t.nEligible !== undefined ? t.nEligible : (t.count || 0),
    t.nTotal !== undefined ? t.nTotal : (t.count || 0),
    `"${(t.concentration || "").replace(/"/g, '""')}"`
  ]);

  const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(r => r.join(","))].join(String.fromCharCode(10));
  const encodedUri = encodeURI(csvContent);
  const link = document.createElement("a");
  link.setAttribute("href", encodedUri);
  link.setAttribute("download", `satmaps_matrix_${DATA.session}_${STATE.matrixGrain}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

function updateFilterStatus() {
  const el = document.getElementById("fb-status");
  if (!el) return;
  const parts = [];
  if (STATE.universe !== "all") parts.push(`Universe: ${STATE.universe}`);
  if (STATE.minAdtv > 0) parts.push(`ADTV ≥ ${STATE.minAdtv}Cr (${STATE.liqMode === "hide" ? "names under it are hidden" : STATE.liqMode})`);
  parts.push(STATE.showEtf ? "ETFs shown" : "ETFs hidden");
  if (STATE.sector) parts.push(`Sector: ${STATE.sector}`);
  if (STATE.industry) parts.push(`Industry: ${STATE.industry}`);
  if (STATE.search) parts.push(`Search: "${STATE.search}"`);
  el.textContent = parts.length ? parts.join(" · ") : "No filters active";
}

function checkUrlHash() {
  const hash = window.location.hash;
  if (hash && hash.startsWith("#theme=")) {
    let token;
    try { token = decodeURIComponent(hash.slice(7)); } catch (_) { return; }
    const match = token.match(/^(sub|industry|sector):(.*)$/);
    const grain = match ? match[1] : null;
    const tName = match ? match[2] : token;
    if (tName) {
      const allRows = allActiveRows();
      if (grain === "sub") {
        const subTheme = (DATA.themes || []).find(theme => theme && theme.name === tName && theme.ind);
        if (subTheme) {
          STATE.industry = subTheme.ind;
          STATE.sector = subTheme.sector || "";
        }
      } else if (grain === "industry") {
        if (allRows.some(r => r.ind === tName)) STATE.industry = tName;
      } else if (grain === "sector") {
        if (allRows.some(r => r.sector === tName)) {
          STATE.sector = tName;
          STATE.industry = "";
        }
      } else if (allRows.some(r => r.ind === tName)) {
        STATE.industry = tName;
      } else if (allRows.some(r => r.sector === tName)) {
        STATE.sector = tName;
        STATE.industry = "";
      } else {
        // Legacy untyped sub-theme links remain usable; parent grain matches
        // above keep their historical precedence in an exact-name collision.
        const subTheme = (DATA.themes || []).find(theme => theme && theme.name === tName && theme.ind);
        if (subTheme) {
          STATE.industry = subTheme.ind;
          STATE.sector = subTheme.sector || "";
        }
      }
    }
  }
}

function htmlEscape(str) {
  if (!str) return "";
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function setBeginnerStep(step) {
  STATE.beginnerStep = step;
  document.querySelectorAll(".step-btn").forEach((btn) => {
    btn.classList.toggle("on", btn.dataset.step === step);
  });

  const s1El = document.getElementById("screen-s1");
  const mapEl = document.getElementById("map");
  const bFbEl = document.getElementById("beginner-filterbar");
  const s3El = document.getElementById("screen-s3");
  const s4El = document.getElementById("screen-s4");

  const matrixWrap = document.getElementById("matrixwrap");
  const themesWrap = document.getElementById("themeswrap");
  const bubbleWrap = document.getElementById("bubblewrap");
  const rrgWrap = document.getElementById("rrgwrap");
  const radarWrap = document.getElementById("radarwrap");
  const drawer = document.getElementById("drawer");
  if (matrixWrap) matrixWrap.style.display = "none";
  if (themesWrap) themesWrap.style.display = "none";
  if (bubbleWrap) bubbleWrap.style.display = "none";
  if (rrgWrap) rrgWrap.style.display = "none";
  if (radarWrap) radarWrap.style.display = "none";
  if (drawer) drawer.classList.remove("open");

  const lgEl = document.getElementById("map-legend");
  if (lgEl) lgEl.hidden = step !== "s2";
  if (s1El) s1El.style.display = (step === "s1") ? "block" : "none";
  if (mapEl) mapEl.style.display = (step === "s2") ? "block" : "none";
  if (bFbEl) bFbEl.style.display = (step === "s2") ? "flex" : "none";
  if (s3El) s3El.style.display = (step === "s3") ? "block" : "none";
  if (s4El) s4El.style.display = (step === "s4") ? "block" : "none";

  window.scrollTo({ top: 0, behavior: "smooth" });

  if (step === "s1") {
    // STEP 0.1 (Desk V2 handoff 2026-09-26) — the sector-cards grid is NOT mounted
    // on Words -> Tonight. It was measured at 28,043px tall, against a 3,500px audit
    // budget, and it contradicted Desk V2. The mountCardsOnBeginnerS1() call that
    // caused it is removed here; the function itself is kept (unreferenced callers
    // are dead weight, not a reason to keep a 28,000px page) so the card grid stays
    // reachable from Pro -> View -> classic cards, which is where the spec puts it.
    // Reason it was added in the first place, kept so the mistake is not repeated:
    // the owner asked "why do I still not see the cards" and a first-time viewer
    // landed on Tonight, where #map is hidden. The fix belongs in the NAVIGATION
    // (an explicit Cards entry), not in doubling the height of the landing screen.
    renderS1();
  } else if (step === "s2") {
    render();
  } else if (step === "s3") {
    renderS3(STATE.selectedSymbol);
  } else if (step === "s4") {
    renderS4();
  }
}

// W15 fast-follow: plain-language glosses for the terms beginners hit first.
// Applied at render time to S1 text; dotted underline + hover tooltip.
const JARGON_GLOSS = {
  "EP setups": "jargon-ep-setups",
  "closed above pivot +3d": "jargon-closed-above-pivot",
  "pp RS": "jargon-pp-rs",
  "Pocket Pivots": "jargon-pocket-pivots",
  "tight VCP bases (RMV \u2264 15)": "jargon-tight-vcp",
  "volume spikes": "jargon-volume-spikes",
  "breadth": "jargon-breadth",
  "NEW TONIGHT": "jargon-new-tonight",
};
// G40: micro-cap ADTV in lakhs — "ADTV ₹0.0Cr" reads as broken data when the
// truth is ₹4 lakh. Indian convention below 0.1 Cr.
function fmtAdtv(v) {
  if (v === null || v === undefined || !isFinite(v)) return "—";
  return v < 0.1 ? `₹${(v * 100).toFixed(0)}L` : `₹${v.toFixed(1)}Cr`;
}
function wrapJargon(text) {
  if (!text) return text;
  let out = String(text);
  for (const [term, key] of Object.entries(JARGON_GLOSS)) {
    const gloss = explain(key);              // ONE sentence, from the registry
    if (!gloss) continue;                    // no entry -> no invented gloss
    let safe = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    out = out.replace(new RegExp(safe, "g"),
      `<span class="jargon" tabindex="0"${copyAttr(key)}>${term}</span>`);
  }
  return out;
}

/* ==========================================================================
   A.1 — hover micro-copy: ONE registry, ONE bridge, TWO layers

   Every definition lives in ui/js/copy.js (window.SATMapsCopy.terms) — this file
   owns no copy, so a tag and its read-instruction can never drift apart. The
   build inlines copy.js before every consumer (chart_tv / heatmap / breadth_flow
   / breadth_command / card / this file).

     what    "what is this"   — tags, badges, pills, chips, glyphs, chrome
     how     "how to read it" — the decipher line, at the instrument's read site
     source  ours / ported (and from what) / a builder-published field

   explain(key)            -> the text used for BOTH the hover title and the
                              aria-describedby target (one string, two readers)
   explainAttrs(key)       -> ` data-explain` + `title` + `aria-describedby`
   explainMark(key)        -> ` data-explain` + `aria-describedby` only, for
                              elements that already write their own title
   applyExplainKey(el,key) -> the same stamping on a live element
   applyExplain(root)      -> stamps the surfaces this file does not build itself
                              (card.js cards, the drawer, the workspace) from
                              EXPLAIN_RULES, then ensures the describe nodes
   ensureExplainDefs(root) -> the hidden .explain-def nodes the aria-describedby
                              ids point at (visually hidden, never display:none —
                              that would drop the text out of the a11y tree)

   Keys whose surface is not in this build say so in the copy itself and are
   reported, never silently faked:
     · pill-stagew / pill-wibwtc / stagew / wibwtc — those chart layers are NOT
       shipped (their pills are still commented out in ui/html/shell.html; they
       land with task a6);
     · rme70 — the RME ±70 readout needs the rme250 history loader (task A7).
   ========================================================================== */
const COPY_LIB = (typeof window !== "undefined" && window.SATMapsCopy) ? window.SATMapsCopy : null;
// The registry's HTML form for the strings this file builds itself.
function copyAttr(key, extra) {
  try {
    if (!COPY_LIB || typeof COPY_LIB.attrs !== "function") return "";
    return COPY_LIB.attrs(key, extra);
  } catch (_) { return ""; }
}
function explainEntry(key) {
  try {
    if (!key || !COPY_LIB || typeof COPY_LIB.entry !== "function") return null;
    return COPY_LIB.entry(key);
  } catch (_) { return null; }
}
// One string, two readers: the hover title and the aria-describedby target.
function explain(key) {
  try {
    if (!COPY_LIB || typeof COPY_LIB.title !== "function") return "";
    return COPY_LIB.title(key);
  } catch (_) { return ""; }
}
function explainEsc(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/"/g, "&quot;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
// Attributes for one element: data-explain (the sweep's hook) + title + the
// aria-describedby id that ensureExplainDefs() creates.
function explainAttrs(key) {
  if (!explainEntry(key)) return "";
  return explainMark(key) + ` title="${explainEsc(explain(key))}"`;
}
// Same, without a title — for elements that already write their own title.
function explainMark(key) {
  if (!explainEntry(key)) return "";
  const k = explainEsc(key);
  return ` data-explain="${k}" aria-describedby="exp-${k}"`;
}
// The live-element form of explainAttrs (never overwrites an existing title).
function applyExplainKey(el, key) {
  if (!el || !explainEntry(key)) return el;
  if (typeof el.setAttribute !== "function") return el;
  if (!el.getAttribute("data-explain")) el.setAttribute("data-explain", key);
  if (!el.getAttribute("aria-describedby")) el.setAttribute("aria-describedby", "exp-" + key);
  const cur = el.getAttribute("title");
  if (!cur || !String(cur).trim()) el.setAttribute("title", explain(key));
  return el;
}

// The chip's badge is chosen by several branches; its own class already names the
// state, so the registry key is looked up once, from the element — never re-derived
// per branch, and never a second copy of the mapping.
const EXPLAIN_BADGE_BY_CLASS = [
  ["badge-coiled", "badge-coiled"],
  ["badge-thrust", "badge-thrust"],
  ["badge-ss", "badge-ss"],
  ["badge-uc", "badge-uc"],
  ["badge-reactor", "badge-reactor"],
];
function explainBadgeKeyFor(el) {
  if (!el || !el.classList) return "badge-thrust";
  for (const pair of EXPLAIN_BADGE_BY_CLASS) {
    if (el.classList.contains(pair[0])) return pair[1];
  }
  const t = el.getAttribute("title") || "";
  if (t.indexOf("Squeeze") >= 0) return "squeeze";
  return "badge-rvol";
}

// The surfaces this file does not build itself (ui/js/card.js cards, the drawer's
// instrument lines, the workspace header). Selector → registry key, applied in
// order; `text` matches against the element's own label text when a selector is
// shared by several keys (the four word-meters).
const EXPLAIN_RULES = [
  { sel: ".tl-set", key: "tl-lights" },
  { sel: ".tl", key: "tl-lights" },
  { sel: ".rc-g1, .rc-g1-off", key: "strip-g1" },
  { sel: ".rc-g1-note", key: "strip-g1" },
  { sel: ".rc-candles-wrap, canvas.rc-candles-cv", key: "mini-candles" },
  { sel: ".rc-px", key: "cw-px" },
  { sel: ".rc-ctx-ind", key: "ctx-line" },
  { sel: ".rc-conseq, .sc-conseq", key: "conseq" },
  { sel: ".rc-why, .sc-why", key: "why-size" },
  { sel: ".rc-rank", key: "rc-rank" },
  { sel: ".rc-ctx-line", key: "ctx-line" },
  { sel: ".wm-row", key: "meters" },
  { sel: ".wm", key: "meters" },
  { sel: ".wm-label", key: "meter-stop", text: "stop room" },
  { sel: ".wm-label", key: "meter-clean", text: "cleanliness" },
  { sel: ".wm-label", key: "meter-liq", text: "liquidity" },
  { sel: ".wm-label", key: "meter-quality", text: "quality" },
  { sel: ".badge-new", key: "badge-new" },
  { sel: ".badge-age", key: "badge-age" },
  { sel: ".badge-ss", key: "badge-ss" },
  { sel: ".badge-coiled", key: "badge-coiled" },
  { sel: ".badge-thrust", key: "badge-thrust" },
  { sel: ".badge-uc", key: "badge-uc" },
  { sel: ".badge-reactor", key: "badge-reactor" },
  { sel: ".badge-t2t, .hazard-alert.t2t", key: "badge-hazard-t2t" },
  { sel: ".badge-circuit, .hazard-alert.circuit", key: "badge-hazard-circuit" },
  { sel: ".badge-illiquid, .hazard-alert.liquidity", key: "badge-hazard-illiquid" },
  { sel: ".ss-star", key: "ss" },
  { sel: ".thin-tag", key: "thin-tag" },
  { sel: ".themepill", key: "themepill" },
  { sel: ".sec-pills", key: "sec-pills" },
  { sel: ".chip", key: "map-chip" },
  { sel: ".intel-line", key: "intel-line" },
  { sel: ".cw-ticker", key: "cw-sym" },
  { sel: ".cw-px", key: "cw-px" },
  { sel: ".cw-chg", key: "cw-chg" },
  { sel: ".cw-sub", key: "cw-sub" },
  { sel: ".cw-cat", key: "cw-cat" },
  { sel: "#cw-hud-ema, .cw-hud-ema", key: "avwap" },
  { sel: "#cw-hud-quant, .cw-hud-quant", key: "zext" },
  { sel: ".cw-hud > span, .cw-hud", key: "cw-hud" },
  { sel: ".tp-dist", key: "tp-dist" },
  { sel: ".young-base-pill, .cap-pill, .risk-bound-pill", key: "size-pill" },
  // A.1 (hover micro-copy): the surfaces the shell and this file own that the
  // rules above do not reach. The Phase 5-7 modules (breadth_flow, breadth_command,
  // heatmap) stamp their own DOM from the same registry at render time.
  { sel: "#flowcanvas", key: "themepill" },
  { sel: ".lg-item, .lg-swatch", key: "map-legend" },
  { sel: "#rrg, #rrg-legend, #rrgnote", key: "view-rrg" },
  { sel: ".s1-hero-word", key: "s1-hero-word" },
  { sel: ".s1-heartbeat, .s1-heartbeat-cap", key: "s1-heartbeat" },
  { sel: ".hud-title, #lux-chart-container", key: "cw-chart" },
  { sel: ".bm-hud", key: "rs63" },
  { sel: ".drawer-more > summary", key: "cw-panel-head" },
  { sel: ".tape-block-title", key: "tape-blocks" },
  { sel: ".tr-table th, .tr-chips button", key: "view-track" },
];

// Stamp a rendered subtree. Additive by construction: it only ever adds
// data-explain / aria-describedby, and a title only where none exists — no
// interaction, class, size or text is touched, and any failure is swallowed.
function applyExplain(root) {
  try {
    const host = root || (typeof document !== "undefined" ? document : null);
    if (!host || typeof host.querySelectorAll !== "function") return 0;
    let n = 0;
    for (const rule of EXPLAIN_RULES) {
      if (!explainEntry(rule.key)) continue;
      let els = [];
      try { els = host.querySelectorAll(rule.sel); } catch (_) { els = []; }
      els.forEach((el) => {
        if (rule.text) {
          const own = (el.textContent || "").trim().toLowerCase();
          if (own.indexOf(rule.text) !== 0) return;
        }
        applyExplainKey(el, rule.key);
        n += 1;
      });
    }
    ensureExplainDefs(host);
    return n;
  } catch (_) { return 0; }
}
// The aria-describedby targets: one hidden node per key actually on the page, so
// a screen reader hears exactly the sentence a sighted reader hovers. Visually
// hidden (clip), never display:none — that would remove it from the a11y tree.
function ensureExplainDefs(root) {
  try {
    if (typeof document === "undefined" || !document.createElement) return 0;
    const scope = root || document;
    let box = document.getElementById("explain-defs");
    if (!box) {
      box = document.createElement("div");
      box.id = "explain-defs";
      box.className = "explain-defs";
      (document.body || document.documentElement).appendChild(box);
    }
    const keys = new Set();
    (scope.querySelectorAll ? scope.querySelectorAll("[data-explain]") : []).forEach((el) => {
      const k = el.getAttribute("data-explain");
      if (!k || !explainEntry(k)) return;
      keys.add(k);
      // A stamped element with no title of its own gets the registry's copy, so
      // the HTML only ever carries the KEY — the sentence lives in one place.
      const cur = el.getAttribute("title");
      if (!cur || !String(cur).trim()) el.setAttribute("title", explain(k));
      if (!el.getAttribute("aria-describedby")) el.setAttribute("aria-describedby", "exp-" + k);
    });
    keys.forEach((k) => {
      const id = "exp-" + k;
      if (document.getElementById(id)) return;
      const s = document.createElement("span");
      s.id = id;
      s.className = "explain-def";
      s.textContent = explain(k);
      box.appendChild(s);
    });
    return keys.size;
  } catch (_) { return 0; }
}


/* BUG G42 2026-09-18 */

/* BUG G31 2026-09-18 — IST session-clock guardrail banners */
function istNowParts() {
  const fmt = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "short", hour: "2-digit", minute: "2-digit",
    hour12: false, hourCycle: "h23"
  });
  const parts = Object.fromEntries(fmt.formatToParts(new Date()).map((p) => [p.type, p.value]));
  const hh = Number(parts.hour);
  const mm = Number(parts.minute);
  return { hh, mm, mins: hh * 60 + mm, weekday: parts.weekday };
}
function sessionClockMessage() {
  const { mins, weekday } = istNowParts();
  if (["Sat", "Sun"].includes(weekday)) return null;
  // NSE cash approx 09:15–15:30 IST
  if (mins >= 9 * 60 + 15 && mins < 9 * 60 + 45) {
    return { level: "info", text: "Opening range (09:15–09:45 IST) — wait for the range to form before chasing." };
  }
  if (mins >= 14 * 60 + 45 && mins < 15 * 60) {
    return { level: "warn", text: "15:00 IST approach — late-day chase risk; size down or stand aside." };
  }
  if (mins >= 15 * 60 && mins < 15 * 60 + 30) {
    return { level: "warn", text: "Square-off window (after 15:00 IST) — avoid fresh momentum entries." };
  }
  if (mins >= 15 * 60 + 30 && mins < 16 * 60) {
    return { level: "info", text: "Cash session closed (≈15:30 IST). Map is EOD context." };
  }
  return null;
}
// ── S-14f (2026-10-02) · §6.2 item 8 / E10: the masthead ticker tape. ─────────
// Today's biggest movers scroll as a thin ribbon under the nav (E10 reference,
// design/previews/newsprint_effects.html). Constraints adjudicated in
// design/AUTONOMOUS_DECISIONS_2026-09-29.md (DEC-049): non-clickable ribbon
// (plain spans, zero handlers — no moving click target; the A5 ranked strips
// stay static), pause on hover / offscreen / hidden tab, static non-scrolling
// list under reduced motion, values snap (no count-up). Items carry data-sym so
// the E12 bus below dims them like every other symbol surface.
function mtickEscape(v) {
  return String(v == null ? "" : v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function mtickItemHtml(r) {
  const cls = r.c > 0 ? "up" : "down";
  const pct = (r.c > 0 ? "+" : "") + r.c.toFixed(2) + "%";
  return '<span class="mtick-item" data-sym="' + mtickEscape(r.s) + '"><b>' + mtickEscape(r.s) + '</b><i class="' + cls + '">' + pct + "</i></span>";
}
function renderMastheadTicker() {
  const header = document.querySelector("header.map-header") || document.querySelector("header");
  if (!header) return null;
  let host = document.getElementById("masthead-ticker");
  if (!host) {
    host = document.createElement("div");
    host.id = "masthead-ticker";
    host.className = "masthead-ticker";
    host.setAttribute("role", "group");
    host.setAttribute("aria-label", "Masthead ticker — today's biggest movers by absolute change");
    const topbar = header.querySelector(".satmaps-topbar");
    if (topbar && topbar.parentNode) topbar.parentNode.insertBefore(host, topbar.nextSibling);
    else header.insertBefore(host, header.firstChild);
  }
  const rows = (typeof allActiveRows === "function") ? allActiveRows()
    : ((typeof DATA !== "undefined" && DATA && Array.isArray(DATA.rows)) ? DATA.rows : []);
  // Liquidity floor: 20-day turnover > ₹1Cr — the row field the Map's size
  // encoding uses (adtvCr); the E10 gallery's turnoverCr filter maps to it.
  const movers = rows.filter((r) => r && r.s &&
      typeof r.c === "number" && isFinite(r.c) &&
      typeof r.adtvCr === "number" && isFinite(r.adtvCr) && r.adtvCr > 1)
    .sort((a, b) => Math.abs(b.c) - Math.abs(a.c))
    .slice(0, 40);
  if (!movers.length) { host.hidden = true; return null; }
  host.hidden = false;
  let track = host.querySelector(".mtick-track");
  if (!track) {
    host.innerHTML = '<span class="mtick-label">Movers</span>' +
      '<span class="mtick-viewport"><span class="mtick-track" id="masthead-ticker-track"></span></span>';
    track = host.querySelector(".mtick-track");
  }
  let reduced = false;
  try {
    if (window.vz && typeof window.vz.reducedMotion === "function") reduced = !!window.vz.reducedMotion();
    else if (window.matchMedia) reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  } catch (e) { reduced = false; }
  const items = movers.map(mtickItemHtml).join("");
  track.innerHTML = reduced ? items : (items + '<span class="mtick-dup" aria-hidden="true">' + items + "</span>");
  host.classList.toggle("is-static", reduced);
  if (reduced) { track.style.transform = ""; return host; }
  if (host.__mtickAnim) return host;
  host.__mtickAnim = true;
  let x = 0, pHover = false, pOff = false, pHidden = !!document.hidden;
  const paused = () => pHover || pOff || pHidden;
  const total = () => track.scrollWidth / 2;
  const step = () => {
    if (!paused()) {
      x -= 0.6;
      const t = total();
      if (t > 0 && -x >= t) x = 0;
      track.style.transform = "translateX(" + x.toFixed(1) + "px)";
    }
    requestAnimationFrame(step);
  };
  host.addEventListener("mouseenter", () => { pHover = true; });
  host.addEventListener("mouseleave", () => { pHover = false; });
  try {
    const io = new IntersectionObserver((entries) => {
      // Edge-adjacent entries can report isIntersecting with a zero-area
      // intersection; treat that as offscreen so an entirely clipped ticker
      // does not keep its animation clock running at the viewport boundary.
      entries.forEach((e) => { pOff = !e.isIntersecting || e.intersectionRatio <= 0; });
    }, { threshold: [0, 0.000001] });
    io.observe(host);
  } catch (e) { /* no IO — hover/hidden still pause */ }
  document.addEventListener("visibilitychange", () => { pHidden = document.hidden; });
  requestAnimationFrame(step);
  return host;
}
// ── S-14f (2026-10-02) · §6.2 item 10 / E12: the cross-highlight bus. ─────────
// The gallery's xhRegister/xhSet ported small and inline: hovering ANY element
// that carries data-sym / data-symbol dims every other symbol-bearing element to
// 15% opacity (focus + context; total-dim only, no data change, no per-panel
// logic). The dim is one class toggle — instant by construction, so it is
// identical under reduced motion (nothing to disable).
function initCrossHighlightBus() {
  if (typeof window.xhSet === "function" && window.xhSet.__s14f) return window.xhSet;
  const listeners = new Set();
  let current = null;
  window.xhRegister = (fn) => {
    if (typeof fn !== "function") return () => {};
    listeners.add(fn);
    try { fn(current); } catch (e) { /* registration never breaks a surface */ }
    return () => listeners.delete(fn);
  };
  window.xhSet = (sym) => {
    sym = sym == null || sym === "" ? null : String(sym);
    if (sym === current) return;
    current = sym;
    listeners.forEach((fn) => { try { fn(sym); } catch (e) { /* one listener never breaks the bus */ } });
  };
  window.xhClearIf = (sym) => {
    if (sym == null || current !== String(sym)) return false;
    window.xhSet(null);
    return true;
  };
  window.xhSet.__s14f = true;
  window.xhRegister((sym) => {
    const all = document.querySelectorAll("[data-sym],[data-symbol]");
    for (let i = 0; i < all.length; i++) {
      const el = all[i];
      const own = el.getAttribute("data-sym") || el.getAttribute("data-symbol");
      el.classList.toggle("xh-dim", !!sym && own !== sym);
    }
  });
  document.addEventListener("mouseover", (e) => {
    const t = e.target;
    const el = (t && t.closest) ? t.closest("[data-sym],[data-symbol]") : null;
    window.xhSet(el ? (el.getAttribute("data-sym") || el.getAttribute("data-symbol")) : null);
  }, true);
  document.addEventListener("focusin", (e) => {
    const t = e.target;
    const el = (t && t.closest) ? t.closest("[data-sym],[data-symbol]") : null;
    window.xhSet(el ? (el.getAttribute("data-sym") || el.getAttribute("data-symbol")) : null);
  }, true);
  document.addEventListener("focusout", (e) => {
    const t = e.relatedTarget;
    const el = (t && t.closest) ? t.closest("[data-sym],[data-symbol]") : null;
    window.xhSet(el ? (el.getAttribute("data-sym") || el.getAttribute("data-symbol")) : null);
  }, true);
  document.addEventListener("pointerout", (e) => {
    if (e.relatedTarget == null) window.xhSet(null);
  }, true);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") window.xhSet(null);
  });
  window.addEventListener("blur", () => window.xhSet(null));
  return window.xhSet;
}
function mapShadeOn() {
  try { return localStorage.getItem("satmaps_map_shade") === "1"; } catch (e) { return false; }
}
function renderSessionClockBanner() {
  let el = document.getElementById("session-clock-banner");
  if (!el) {
    el = document.createElement("div");
    el.id = "session-clock-banner";
    el.className = "session-clock-banner";
    el.setAttribute("role", "status");
    const host = document.getElementById("band-tape") || document.querySelector("header");
    if (host && host.parentNode) host.parentNode.insertBefore(el, host.nextSibling);
    else document.body.prepend(el);
  }
  const msg = sessionClockMessage();
  if (!msg) { el.hidden = true; el.textContent = ""; return; }
  el.hidden = false;
  el.className = "session-clock-banner " + msg.level;
  el.textContent = msg.text;
}

// P1-14 item 3 (addendum §4.1, 2026-09-23): the surveillance banner is now a
// STATUS CHIP inside the pulse strip (I1) instead of a full-width row above the
// content — that row cost 23px of the chrome budget. ONE message, one
// implementation: the strip's data item renders this text (compact) and carries
// the full sentence in its hover copy. A legacy #surv-banner node is removed.
//
// R14 (master spec, session-integrity finding, 2026-09-26): `meta.as_of` is the
// NSE SURVEILLANCE FILE's publication date — NOT the market session, and the two
// are expected to differ (a 25 Sep build carries the 23 Sep ASM/ESM file). The
// chip used to print that date bare, so a fresh build read as stale. The date is
// now always introduced by its own label, its age in sessions is printed from the
// payload's own session list, and the session rides in the same chip (the EOD
// item's value, read from DATA.session — the payload's own top-level key, never
// the file name and never DATA.callScore). Two dates, two labels, one strip item.
function surveillanceAgeSessions(asOf, session) {
  // How many trading sessions separate the surveillance file from the session on
  // screen. Counted from the payload's own DATA.sessionDates, so the number is a
  // fact about the data, not an inference from the calendar. Absent / unlisted →
  // null, and the caller prints no age rather than a guessed one.
  try {
    if (!asOf || !session) return null;
    const d = (typeof DATA !== "undefined" && DATA && Array.isArray(DATA.sessionDates)) ? DATA.sessionDates : null;
    if (!d || d.length < 2) return null;
    const i = d.indexOf(String(asOf));
    const j = d.indexOf(String(session));
    if (i < 0 || j < 0) return null;
    const gap = j - i;
    return (gap > 0) ? gap : null;
  } catch (_) { return null; }
}
function surveillanceMessage() {
  const v = (typeof DATA !== "undefined" && DATA && DATA.intel) ? DATA.intel : null;
  const meta = (v && v.meta) ? v.meta : null;
  const note = "Source: LTASM/STASM only (no GSM).";
  const session = (typeof DATA !== "undefined" && DATA && DATA.session) ? String(DATA.session) : null;
  const sessTxt = session ? " · session on screen " + session : "";
  // label = the short warn text painted on the pulse chip (item 3, addon §5.5); text
  // (above/below) stays the full sentence and is carried as the chip's title tooltip.
  const behindLabel = (age) => (age === null) ? "SURV FEED UNAVAILABLE" : "SURV FEED " + age + (age === 1 ? " SESSION BEHIND" : " SESSIONS BEHIND");
  if (!meta) return { level: "warn", text: "Surveillance feed unavailable — session " + (session || "unknown") + " — " + note, short: "surv feed unavailable", label: "SURV FEED UNAVAILABLE" };
  if (meta.status === "ok" && meta.as_of) {
    const age = surveillanceAgeSessions(meta.as_of, session);
    const ageTxt = (age === null) ? "" : " · " + age + (age === 1 ? " session" : " sessions") + " behind the session";
    // The compact chip names BOTH dates: the surveillance file's own date, and
    // the session on screen. Two dates in one chip, each introduced by its own
    // label, so "2026-09-23 · … session 2026-09-25" can never be read as a stale
    // 23 Sep build. The session is the payload's DATA.session — the same value
    // the EOD field of this very chip prints.
    const chipTxt = "surv feed " + meta.as_of + ageTxt + (session ? " · session " + session : "");
    return { level: "ok", text: "Surveillance feed as of " + meta.as_of + ageTxt + " (" + (meta.rows || 0) + " symbols)" + sessTxt + " — the feed's own age, not the session's — " + note,
             short: chipTxt, label: behindLabel(age) };
  }
  if (meta.status === "stale") {
    const age = surveillanceAgeSessions(meta.as_of, session);
    const ageTxt = (age === null) ? "" : " · " + age + (age === 1 ? " session" : " sessions") + " behind the session";
    return { level: "warn", text: "Surveillance feed stale (as of " + (meta.as_of || "?") + ageTxt + ")" + sessTxt + " — the feed's own age, not the session's — " + note,
             short: "surv feed stale" + (meta.as_of ? " · " + meta.as_of : "") + ageTxt + (session ? " · session " + session : ""), label: behindLabel(age) };
  }
  return { level: "warn", text: "Surveillance feed unavailable — session " + (session || "unknown") + " — " + note, short: "surv feed unavailable", label: "SURV FEED UNAVAILABLE" };
}
function renderSurveillanceBanner() {
  const el = document.getElementById("surv-banner");
  if (el && el.parentNode) el.parentNode.removeChild(el);
  try { renderPulseStrip(); } catch (_) { /* the strip is never fatal */ }
  return null;
}

// G10: surveillance + large-print intel from the evidence store (absent = absent)
function intelBlockHtml(sym) {
  const v = DATA.intel;
  if (!v) return "";
  const sur = v.surveillance && v.surveillance[sym];
  const deals = (v.deals && v.deals[sym]) || [];
  if (!sur && !deals.length) return "";
  const surHtml = sur ? `<div class="intel-line">${icon("warning", 12)} Surveillance: <b>${sur.stage}</b> <span class="intel-date">(listed ${sur.date})</span> — heightened-exchange monitoring; trade smaller and expect sharper swings.</div>` : "";
  const dealHtml = deals.length ? deals.map((d) =>
    `<div class="intel-line">◆ ${d.kind} print ${d.date}: <b>${d.client}</b> ${d.side} ${d.qty || "?"} @ ₹${d.price || "?"}</div>`).join("") : "";
  return `<details class="intel-block"><summary>Market intel (surveillance &amp; large prints) — informational, from exchange filings</summary><div class="intel-body">${surHtml}${dealHtml}</div></details>`;
}

function s1BreadthSeries() {
  // Real breadth history only — the same series the header sparkline reads
  // (payload.breadth.series.above50dma). Absent or too short = no chart, and the
  // caption says which input was missing instead of drawing a decorative line.
  try {
    const b = (typeof DATA !== "undefined" && DATA && DATA.breadth) ? DATA.breadth : null;
    const s = (b && b.series && Array.isArray(b.series.above50dma)) ? b.series.above50dma : null;
    if (!s || s.length < 3) return null;
    const vals = s.map(Number).filter((v) => isFinite(v));
    return vals.length >= 3 ? vals : null;
  } catch (_) { return null; }
}

function s1HeartbeatSvg(series, w, h) {
  if (!series || series.length < 3) return "";
  const lo = Math.min.apply(null, series), hi = Math.max.apply(null, series);
  const span = (hi - lo) || 1;
  const step = w / (series.length - 1);
  const pts = series.map((v, i) => (i * step).toFixed(1) + "," + (h - ((v - lo) / span) * h).toFixed(1)).join(" ");
  const last = series[series.length - 1];
  const lastY = (h - ((last - lo) / span) * h).toFixed(1);
  const cls = last >= series[0] ? "s1-hb-up" : "s1-hb-down";
  const label = "share of names above their 50-day average, last " + series.length + " sessions: " +
    lo.toFixed(1) + "% low to " + hi.toFixed(1) + "% high, latest " + last.toFixed(1) + "%";
  return '<svg class="s1-heartbeat ' + cls + '" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h + '" role="img" aria-label="' + label + '"' + copyAttr("s1-heartbeat") + '>' +
    '<polyline points="' + pts + '" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>' +
    '<circle cx="' + w + '" cy="' + lastY + '" r="2.5" fill="currentColor"/></svg>';
}

function s1SignedNum(v, decimals) {
  if (v === null || v === undefined || !isFinite(Number(v))) return "—";
  const n = Number(v);
  return (n >= 0 ? "+" : "") + n.toFixed(decimals === undefined ? 0 : decimals);
}

// ════════════════════════════════════════════════════════════════════════════
// I1 (design uplift Part I1, 2026-09-23) — THE PULSE STRIP.
// ----------------------------------------------------------------------------
// ONE 36px sticky row under the top bar, on EVERY screen, carrying the market
// pulse. It is the chrome-budget answer of addendum §4.1 and the candidate
// replacement for the tape + sector pills + legend clutter.
//
// ADDITIVE, per the owner's DEC-005: "the tape stays until the pulse strip is
// built AND gated" — so this build ADDS the strip and proves number parity; it
// removes nothing. The swap is the owner's call at Gate V.
//
// Every item is a button; every value is the payload field named in its copy
// entry (one source per number, R5 — the strip never re-derives a reading):
//   1. regime word + sessions since the flip   DATA.regime.{regime,sessionsSinceFlip}
//   2. XP value + band                         DATA.breadth.xp.{latest,band}
//   3. net breadth today                       DATA.regime.netBreadth
//   4. % above the 50-day average (+ 20-session sparkline)
//                                              DATA.regime.breadthAbove50dma,
//                                              DATA.breadth.series.above50dma
//   5. portfolio heat                          ui/js/card.js portfolioHeat (A10)
//   6. data session chip (+ a stale chip when the surveillance feed is stale)
//                                              DATA.session, DATA.intel.meta
// Clicking an item opens the screen that owns the number — the Breadth screen
// scrolled to its instrument (items 1-4, 6), or the Setups screen's heat bar
// (item 5, whose home is A10's bar; the doc's "each item opens Breadth" has no
// instrument for heat — recorded in V_report.md).
// ════════════════════════════════════════════════════════════════════════════
function pulseFmt(v, dp) {
  if (v === null || v === undefined || !isFinite(Number(v))) return null;
  return Number(v).toFixed(dp === undefined ? 1 : dp);
}
function pulseSignedInt(v) {
  if (v === null || v === undefined || !isFinite(Number(v))) return null;
  const n = Math.round(Number(v));
  return (n >= 0 ? "+" : "") + n;                 // the tape's own f"{n:+d}"
}
function pulseNum(v) {
  if (v === null || v === undefined || !isFinite(Number(v))) return null;
  return String(Number(v));     // payload floats print as written (38.3 -> "38.3")
}
// §6.2 stat-row draw-in: the >50DMA spark plays its column draw-in once per load.
let PULSE_SPARK_DRAWN = false;
function pulseSparkSvg(series, w, h) {
  // §6.2 chart weight: thick day-columns (bar ≥ 60% of slot, 2px gaps) coloured
  // up/down by session-over-session change of %above-50DMA. Thin polyline retired
  // on this masthead spark; full Breadth instruments may still use lines.
  if (!Array.isArray(series) || series.length < 2) return "";
  const vals = series.filter((v) => v !== null && v !== undefined && isFinite(Number(v))).map(Number);
  if (vals.length < 2) return "";
  const lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
  const span = (hi - lo) || 1;
  const n = vals.length;
  const slot = w / n;
  // Prefer bar >= 60% of slot; use 2px gaps only when the slot is wide enough.
  const gap = (slot >= 5) ? 2 : Math.max(0.35, slot * 0.3);
  const barW = Math.max(1, slot - gap);
  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);
  const bars = vals.map((v, i) => {
    const x = i * slot + (slot - barW) / 2;
    const top = yOf(v);
    const barH = Math.max(0.5, h - top - 1);
    const dir = i === 0 ? "flat" : (v >= vals[i - 1] ? "up" : "down");
    return '<rect class="pulse-spark-col pulse-spark-col-' + dir + '" style="--i:' + i +
      '" x="' + x.toFixed(1) +
      '" y="' + top.toFixed(1) + '" width="' + barW.toFixed(1) + '" height="' + barH.toFixed(1) + '"/>';
  }).join("");
  // §6.2 stat-row draw-in: the columns rise from the baseline, staggered left to
  // right — on the FIRST strip of the load only (the CSS animation runs once; a
  // later re-render must not replay it). Reduced motion lands the bars at their
  // final state instantly (the media query simply does not run the animation).
  const drawCls = PULSE_SPARK_DRAWN ? "" : " pulse-spark-in";
  PULSE_SPARK_DRAWN = true;
  return '<svg class="pulse-spark' + drawCls + '" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + " " + h +
    '" aria-hidden="true" focusable="false">' + bars + "</svg>";
}
// A10's heat is the only strip item that costs real work (paBuckets walks every
// active row, ~4ms). Its inputs are the settings + the active row set, so it is
// memoised on exactly those — the strip then costs ~1ms per render instead of
// ~5ms on the interaction path.
let pulseHeatMemo = { key: null, heat: null };
function pulseHeatCached() {
  const key = [
    STATE.capital, STATE.riskPct, STATE.maxExpPct, STATE.riskProfile,
    STATE.showEtf ? 1 : 0, (DATA && DATA.session) ? DATA.session : "",
    (DATA && DATA.rows) ? DATA.rows.length : 0
  ].join("|");
  if (pulseHeatMemo.key === key) return pulseHeatMemo.heat;
  let heat = null;
  try {
    const api = paApi();
    const buc = paBuckets(allActiveRows());
    if (api && buc) heat = paHeatModel(buc);
  } catch (_) { heat = null; }
  pulseHeatMemo = { key: key, heat: heat };
  return heat;
}
function pulseModel() {
  const reg = (DATA && DATA.regime) ? DATA.regime : {};
  const b = (DATA && DATA.breadth) ? DATA.breadth : {};
  const xp = (b.xp && typeof b.xp === "object") ? b.xp : null;
  const series = (b.series && Array.isArray(b.series.above50dma)) ? b.series.above50dma : null;
  const meta = (DATA && DATA.intel && DATA.intel.meta) ? DATA.intel.meta : null;
  const heat = pulseHeatCached();
  return {
    regime: reg.regime ? String(reg.regime) : null,
    sessions: (reg.sessionsSinceFlip === null || reg.sessionsSinceFlip === undefined) ? null : reg.sessionsSinceFlip,
    flipSession: reg.flipSession || null,
    xpLatest: xp ? xp.latest : null,
    xpBand: xp ? xp.band : null,
    xpSuspect: xp ? !!xp.suspect : false,
    xpUniverse: xp ? xp.universe : null,
    netBreadth: (reg.netBreadth === null || reg.netBreadth === undefined) ? null : reg.netBreadth,
    above50: (reg.breadthAbove50dma === null || reg.breadthAbove50dma === undefined) ? null : reg.breadthAbove50dma,
    spark: series ? series.slice(-20) : null,
    heat: heat,
    session: (DATA && DATA.session) ? String(DATA.session) : null,
    surAsOf: meta ? meta.as_of : null,
    surStatus: meta ? meta.status : null,
    surRows: meta && (meta.rows !== undefined) ? meta.rows : null
  };
}
/* "UNAVAILABLE" -> "Unavailable"; "2 SESSIONS BEHIND" -> "2 sessions behind".
   Two-letter states such as OK keep their capitals, because "Ok" reads as a typo.
   Display only: no state value, comparison or attribute changes. */
function sentenceCaseState(s) {
  const t = String(s === null || s === undefined ? "" : s).trim();
  if (!t) return t;
  if (t.length <= 2) return t.toUpperCase();
  return t.charAt(0).toUpperCase() + t.slice(1).toLowerCase();
}
function pulseItemsHtml(m) {
  const parts = [];
  // 1 · REGIME — sg-05 (S-14e): the cell is caption-then-value. The VALUE is the regime
  // word (coloured by data-regime), its static dot rides after the word, and the
  // sessions-since-flip count is the 13px sub beside it (reference 01 + add-on §5.2).
  const sessTxt = (m.sessions === null) ? "—" : (Number(m.sessions) === 0 ? "since today" : htmlEscape(String(m.sessions)) + (Number(m.sessions) === 1 ? " session" : " sessions"));
  /* V1-C (2026-10-07, amateur-comprehension pass): the six captions below are read
     on EVERY screen. Each one is now plain words plus a hover title that says what
     the number measures and what would make it wrong. "DMA", "REGIME", "net
     breadth" and "Open-position risk / max cap" were unexplained abbreviations and
     shorthand; the values, colours, glyphs and element ids are unchanged. */
  parts.push('<button type="button" class="pulse-item" id="pulse-regime" data-pulse="breadth" data-instr="heartbeat" data-regime="' + htmlEscape(m.regime ? String(m.regime) : "") + '"' + copyAttr("pulse-regime") + ' title="The market state the tool is trading in. BEAR means 40% or fewer eligible stocks are above their own 50-day average price. The number under it is how long the state has held.">' +
    '<span class="pulse-k">Market state</span>' +
    '<span class="pulse-v num">' + (m.regime ? htmlEscape(m.regime) : "—") + (m.regime ? '<i class="pulse-dot" aria-hidden="true"></i>' : '') +
    '<span class="pulse-sub">' + sessTxt + '</span></span></button>');
  // 2 · XP value + band (band word 13px per add-on §5.2, beside the value)
  const xpTxt = (pulseFmt(m.xpLatest, 1) === null) ? "—" : pulseFmt(m.xpLatest, 1);
  parts.push('<button type="button" class="pulse-item" id="pulse-xp" data-pulse="breadth" data-instr="xp"' + copyAttr("pulse-xp") + ' title="Breadth energy: how strong the breadth reading is on the tool\u2019s own scale. A higher number is a stronger reading. The word beside it is the band this reading falls in.">' +
    '<span class="pulse-k">Breadth energy</span>' +
    '<span class="pulse-v num">' + xpTxt + (m.xpBand ? '<span class="pulse-sub">' + htmlEscape(String(m.xpBand)) + '</span>' : '') + '</span></button>');
  // 3 · net breadth today — signed, up/down colour + ▲/▼ glyph (sg-05 / add-on §5.2).
  // Zero and unknown stay ink with no glyph.
  const netTxt = pulseSignedInt(m.netBreadth);
  const netN = (m.netBreadth === null || m.netBreadth === undefined || !isFinite(Number(m.netBreadth))) ? null : Number(m.netBreadth);
  const netCls = (netN !== null && netN > 0) ? " is-up" : ((netN !== null && netN < 0) ? " is-down" : "");
  const netGlyph = (netN !== null && netN > 0) ? " ▲" : ((netN !== null && netN < 0) ? " ▼" : "");
  parts.push('<button type="button" class="pulse-item" id="pulse-net" data-pulse="breadth" data-instr="gauge"' + copyAttr("pulse-net") + ' title="Risers minus fallers today. A plus sign means more stocks went up today than went down. A minus sign means the opposite.">' +
    '<span class="pulse-k">Risers minus fallers</span>' +
    '<span class="pulse-v num' + netCls + '">' + (netTxt === null ? "—" : htmlEscape(netTxt) + netGlyph) + '</span></button>');
  // 4 · % above 50DMA — the 20-session sparkline rides the value LINE beside the number
  // (sg-05: `value; optional 60×16 sparkline`), same draw-in, same one-shot.
  const a50 = pulseNum(m.above50);
  parts.push('<button type="button" class="pulse-item" id="pulse-above50" data-pulse="breadth" data-instr="ridge"' + copyAttr("pulse-above50") + ' title="Share of names that trade above their own 50-day average price. The sparkline beside it shows the same reading for the last 20 sessions.">' +
    '<span class="pulse-k">Above 50-day average</span>' +
    '<span class="pulse-v num">' + (a50 === null ? "—" : htmlEscape(a50) + "%") + pulseSparkSvg(m.spark, 60, 16) + '</span></button>');
  // 5 · portfolio heat (A10's own function — never re-derived here)
  const heatTxt = (m.heat && m.heat.capitalSet && typeof m.heat.heatPct === "number")
    ? m.heat.heatPct.toFixed(1) + "% / cap " + m.heat.maxOpenRisk + "%"
    : "— set capital";
  parts.push('<button type="button" class="pulse-item" id="pulse-heat" data-pulse="radar" data-target="pa-heat"' + copyAttr("pulse-heat") + ' title="Total rupees at risk across your open positions, against the maximum you allowed. The second number is your own limit.">' +
    '<span class="pulse-k">Open risk vs your limit</span>' +
    '<span class="pulse-v num">' + htmlEscape(heatTxt) + '</span></button>');
  // 6 · the SURV FEED cell (S-14e, sg-05): label over the warn value, boxed by CSS.
  // The full sentence stays the hover title; the session date it used to carry lives in
  // the masthead stamp (satmaps-session-chip, set by explore.js) — the reference puts it
  // there too, and this cell is the one home of the surveillance message (P1-14 item 3).
  const sur = (function () { try { return surveillanceMessage(); } catch (_) { return null; } })();
  if (sur) {
    /* V1-C (2026-10-07, amateur-comprehension pass): the state word was SHOUTED in
       internal caps — the chip read "Surveillance  UNAVAILABLE", which a beginner reads
       as "this tool is broken" rather than "the feed is not present tonight". The state
       words are unchanged, only the case, and the full sentence stays the tooltip. */
    const surVal = sentenceCaseState(String(sur.label || sur.short).replace(/^SURV FEED\s*/i, ""));
    parts.push('<button type="button" class="pulse-item pulse-data" id="pulse-data" data-pulse="breadth" data-instr="heartbeat" title="An automated check found unusual price or volume. A flag is a thing to look at. It is not a signal to trade. ' + htmlEscape(sur.text) + '"' + copyAttr("pulse-stale", sur.short) + '>' +
      '<span class="pulse-k">Surveillance</span>' +
      '<span class="pulse-v num">' + htmlEscape(surVal) + '</span></button>');
  }
  return parts.join("");
}
// The strip ships in ui/html/shell.html directly under the header. A preview
// built from an older artifact does not carry that node yet (tools/p8_preview.cjs
// substitutes ui/css + ui/js, never the shell), so the container is created in its
// shell position — immediately after header.map-header. Same element, same id:
// the next build finds the shell's own node and this branch never runs. This is
// the same insert-or-find shape renderRadarSections / nlHostEl already use.
function pulseHost() {
  let host = document.getElementById("pulse-strip");
  if (host) return host;
  const header = document.querySelector("header.map-header") || document.querySelector("header");
  if (!header || !header.parentNode) return null;
  host = document.createElement("div");
  host.className = "pulse-strip";
  host.id = "pulse-strip";
  host.setAttribute("role", "group");
  host.setAttribute("aria-label", "Market pulse: market state, breadth energy, risers minus fallers, share above the 50-day average, open risk against your limit, surveillance");
  header.parentNode.insertBefore(host, header.nextSibling);
  return host;
}
// The strip is on every screen and its values never animate (R4): it is rendered
// once at boot and re-rendered only when a surface that feeds it changes (settings
// → the heat item). Values are final from the first frame. A render whose HTML is
// byte-identical is skipped entirely (no DOM write, no copy re-stamp), so the
// strip costs nothing on the common view switch.
let pulseLastHtml = null;
function renderPulseStrip() {
  const host = pulseHost();
  if (!host) return null;
  // V1-A moves this source-backed pulse row into the SatMaps masthead, including
  // Today, so the six values stay visible without a second legacy header strip.
  host.style.display = "";
  const m = pulseModel();
  const html = pulseItemsHtml(m);
  // The draw-in class is stamped on the first strip of the load only. Compare on
  // the normalised html so the next render (same values) does not replace the SVG
  // mid-draw — the class stays in the DOM while the non-drawn variant keys the memo.
  const norm = html.split(" pulse-spark-in").join("");
  if (norm === pulseLastHtml && host.firstChild) return m;
  pulseLastHtml = norm;
  host.innerHTML = html;
  try { applyExplain(host); } catch (_) { /* copy is never fatal */ }
  return m;
}
// Clicking a pulse item changes only the routed screen; the copy-density choice
// remains the user's setting and does not gate access to a data view.
function pulseGo(item) {
  if (!item) return false;
  const view = item.getAttribute("data-pulse") || "breadth";
  const instr = item.getAttribute("data-instr") || null;
  const target = item.getAttribute("data-target") || null;
  try {
    STATE.view = view;
    try { localStorage.setItem("satmaps_view", view); } catch (e) {}
    document.querySelectorAll(".viewmodes button[data-view]").forEach((b) => b.classList.toggle("on", b.dataset.view === view));
    render();
  } catch (_) { return false; }
  const sel = target ? ("#" + target) : (instr ? ('#breadthwrap [data-instr="' + instr + '"]') : null);
  if (sel) {
    const el = document.querySelector(sel);
    if (el && el.scrollIntoView) {
      try { el.scrollIntoView({ behavior: "auto", block: "center" }); } catch (_) { /* scrolling is never fatal */ }
    }
  }
  return true;
}
function wirePulseStrip() {
  const host = pulseHost();
  if (!host) return false;
  host.addEventListener("click", (ev) => {
    const btn = (ev && ev.target && ev.target.closest) ? ev.target.closest(".pulse-item") : null;
    if (!btn) return;
    pulseGo(btn);
  });
  return true;
}

// Tonight (§6.2): a 30px regime word over a breadth mini-heartbeat, then a fixed
// 3-line brief in which EVERY clause is a number with its window and n, then the
// shortlist as the ONE card component in word mode. The narrative paragraph, the
// four stat tiles, the leading/lagging lists and the eight-card grid are gone.
/** Mount the Pro card grid (the sectors -> industries -> tiles tree) on Words step 1.
 *
 *  Why this exists (measured 2026-09-26, tools/why_no_cards.cjs): a first-time
 *  viewer lands on mode=beginner, step=s1. On that step `#map` is display:none, so
 *  the card tree — which lives inside `#map` — was never built. Step 2 showed the
 *  TREEMAP instead. The result: the owner saw only the heatmap, twice, and the cards
 *  upgrade (strata + merit tiers) was invisible from a fresh load in either mode.
 *
 *  How: build the same tree the Pro view builds, into a container that step 1 shows.
 *  render() writes into #map, so this temporarily reveals #map, renders, then moves
 *  the built children into a dedicated beginner container and hands #map back hidden.
 *  Nothing is duplicated: the chips are the same nodes, with the same strata, tiers,
 *  sparklines and the same click handlers.
 *
 *  It is deliberately defensive - a failure here must never blank the Tonight story,
 *  which is why the call site wraps it in try/catch. */
function mountCardsOnBeginnerS1() {
  const map = document.getElementById("map");
  // renderS1 writes into #screen-s1 (measured: "const container = document.getElementById
  // ('screen-s1')"), NOT #s1. The s1El display toggle at setBeginnerStep is a
  // different node. Use the container renderS1 actually fills, and fall back to #s1.
  const s1 = document.getElementById("screen-s1") || document.getElementById("s1");
  if (!map || !s1) return;
  let host = document.getElementById("s1-cards");
  if (!host) {
    host = document.createElement("div");
    host.id = "s1-cards";
    host.className = "s1-cards";
    const head = document.createElement("h3");
    head.className = "s1-cards-head";
    // Use a short description; exact values remain available in the stock detail.
    head.textContent = "Every name tonight, by sector";
    host.appendChild(head);
    const note = document.createElement("p");
    note.className = "muted s1-cards-note";
    note.textContent = "Each tile is today, with two thin strips underneath: five days and one month. "
      + "A green tile with red strips rose today but fell over the week and month.";
    host.appendChild(note);
    s1.appendChild(host);
  }
  // Reveal #map, let render() build the tree, then adopt its children and re-hide.
  const wasHidden = map.style.display === "none" || getComputedStyle(map).display === "none";
  const prevView = STATE.view;
  const savedChildren = Array.from(map.childNodes);
  for (const n of savedChildren) map.removeChild(n);
  map.style.display = "block";
  STATE.view = "classic";
  render();
  const built = Array.from(map.childNodes);
  if (!built.length) {
    // nothing built - put everything back exactly as it was
    for (const n of built) map.removeChild(n);
    for (const n of savedChildren) map.appendChild(n);
    STATE.view = prevView;
    if (wasHidden) map.style.display = "none";
    return;
  }
  for (const n of built) host.appendChild(n);
  for (const n of savedChildren) map.appendChild(n);
  STATE.view = prevView;
  if (wasHidden) map.style.display = "none";
  try { paintStrataLegend(); } catch (e) {}
}

function renderS1() {
  const container = document.getElementById("screen-s1");
  if (!container || !DATA.s1) return;
  const s1 = DATA.s1;
  const reg = (typeof DATA !== "undefined" && DATA && DATA.regime) ? DATA.regime : {};
  const traded = (typeof DATA.traded === "number") ? DATA.traded : null;
  const nTxt = (traded === null) ? "n unavailable (payload.traded)" : "n=" + traded.toLocaleString("en-IN");

  const regimeWord = String(reg.regime || s1.weatherStatus || "—").toUpperCase();
  const series = s1BreadthSeries();
  const hbSvg = series ? s1HeartbeatSvg(series, 640, 54) : "";
  const hbCap = series
    ? "share of names above their 50-day average · last " + series.length + " sessions · latest " + series[series.length - 1].toFixed(1) + "%"
    : "no breadth series in this payload (payload.breadth.series.above50dma) — the heartbeat is left out rather than faked";

  const setups = (s1.newSetups || []);
  const rowsAll = allActiveRows();
  const shortRows = [];
  let withPlan = 0, firstTrigger = null;
  setups.forEach((st, i) => {
    const tlRow = rowsAll.find((x) => x.s === st.s) || st;
    shortRows.push({ sym: st.s, row: tlRow, rank: i + 1 });
    try {
      const pl = g1PlanFor(tlRow);
      if (pl && pl.ok && pl.lv) {
        withPlan++;
        if (firstTrigger === null) firstTrigger = pl.lv.pivot;
      }
    } catch (_) { /* a row without a plan is counted as without one */ }
  });
  const nShort = setups.length;
  const share = (traded && traded > 0) ? ((100 * nShort) / traded).toFixed(2) : null;
  const act = s1.activityRoll || {};

  // A.1: every line carries the key of the term it opens with — the label's
  // meaning and its read-instruction come from the ONE registry, and the line's
  // own numbers stay exactly as the payload wrote them.
  const brief = [
    ["brief-breadth", "Breadth: " + (s1.breadthAdvRatio || "— (payload.s1.breadthAdvRatio)") + " — today, " + nTxt +
      " · net " + s1SignedNum(reg.netBreadth) + " names · median name " + s1SignedNum(reg.medianReturn, 2) + "% today."],
    ["brief-participation", "Participation: " + (act.count === undefined ? "— (payload.s1.activityRoll)" : act.count) + " names printed large order sizes and high delivery (today, " + nTxt + ")" +
      (act.accum === undefined ? "" : " · " + act.accum + " buying-style, " + act.dist + " selling-style") +
      " · " + (s1.unusualCount === undefined ? "—" : s1.unusualCount) + " names with volume at least 2× their usual · " +
      (s1.tightCount === undefined ? "—" : s1.tightCount) + " coiled at RMV ≤ 15 · " +
      (s1.ppCount === undefined ? "—" : s1.ppCount) + " pocket pivots (same " + nTxt + ")."],
    ["brief-shortlist", "Shortlist: " + nShort + " name" + (nShort === 1 ? "" : "s") + " carry a published setup tonight" +
      (share === null ? " (share unavailable: " + nTxt + ")" : " (" + share + "% of the " + traded.toLocaleString("en-IN") + " traded)") +
      " · " + withPlan + " of " + nShort + " quote a full plan (entry · stop · target)" +
      (firstTrigger === null ? " · no trigger in this payload" : " · first trigger ₹" + Number(firstTrigger).toFixed(1)) + "."]
  ];

  const shortHtml = shortRows.map((x) =>
    '<div class="s1-setup-card sc-card" data-symbol="' + htmlEscape(x.sym) + '" tabindex="0">' +
      renderStockCard(x.row, { mode: "beginner", density: STATE.density, rank: x.rank }) +
    '</div>').join("");

  // Part K (P3-05): the Focus Zone REPLACES the shortlist grid in Tonight. The
  // zone is the same object the Setups screen shows (one rule, one list); the
  // brief line above still counts the shortlist the payload published.
  // Owner-reported bug (2026-09-23): this call used to pass `allRows`, which is
  // NOT in renderS1's scope — the ReferenceError was swallowed by the catch, so
  // the Beginner step fell through to "No candidate setups tonight." while Pro
  // showed the zone. It reads allActiveRows() directly now (the same source
  // renderRadar's own zone uses), and a zone failure still falls back honestly.
  const fzZoneTonight = (function () {
    try { return fzZoneNow(allActiveRows()); } catch (_) { return null; }
  })();
  const fzApiRef = fzApi();
  const fzHtml = (fzZoneTonight && fzApiRef)
    ? (fzZoneHeadHtml(fzZoneTonight) +
       ((fzApiRef.fzStrip(fzZoneTonight)) ? `<div class="fz-strip"${copyAttr("fz-strip")}>${htmlEscape(fzApiRef.fzStrip(fzZoneTonight))}</div>` : "") +
       `<div class="fz-cards">${fzCardsHtml(fzZoneTonight)}</div>`)
    : '<div class="muted">No candidate setups tonight.</div>';

  container.innerHTML = `
    <div class="fz-zone" id="fz-zone-s1">
      ${fzHtml}
    </div>
    <!-- K1 (Desk V2 handoff 2026-09-26, Step 1): the Tonight hero heatmap, its
         regime plate, the breadth sparkline under it and the "Open the Map" button
         are DELETED from this screen. Desk V2 is one screen: the market read moves
         into TODAY's T1/T2/T3, and the treemap moves behind Explore -> Map. The
         functions renderHeatmap / the heartbeat SVG are kept - Explore still uses
         them - so nothing else is orphaned.
         What was removed, by key: .s1-hero (regime plate + #s1-hero-map mount),
         .s1-heartbeat-row, the three brief-* lines, #s1-btn-goto-map. -->

    <div class="s1-brief" hidden>
      ${brief.map((bl) => '<div class="s1-brief-line"' + copyAttr(bl[0]) + '>' + bl[1] + '</div>').join("")}
    </div>

    <!-- K1b: the New-listings scouting strip is unmounted from Tonight. The markup
         host stays (hidden) because Step 0.4's ir_ui_probe reads #nl-strip-s1 to
         prove the SECOND host renders the same strip; the CONTENT moves to Explore
         -> All setups in Step 5. The renderer nl2StripHtml is kept. -->
    <div class="nl-strip" id="nl-strip-s1" hidden></div>
  `;

  // K1 (Step 1): the hero-heatmap mount is gone with the hero markup. It was
  // guarded by `if (heroMap)`, so leaving it would have been dead code rather than
  // a crash - but a mount call whose element can never exist is a trap for the next
  // reader, so it is deleted rather than disabled.
  // The heatmap itself is NOT removed from the product: Explore -> Map (Step 5) and
  // the Pro map view both still call renderHeatmap on their own container.

  const fzHostS1 = document.getElementById("fz-zone-s1");
  // K1b: the New-listings strip is no longer RENDERED on Tonight. The host element
  // stays hidden and empty; its content is served by Explore -> All setups in
  // Step 5. The call is removed rather than commented out so a re-render cannot
  // resurrect the strip on a screen that must stay short.
  if (fzHostS1 && fzZoneTonight) {
    fzWireCards(fzHostS1, fzZoneTonight);
    fzHostS1.querySelectorAll(".fz-card").forEach((card) => {
      card.addEventListener("click", () => {
        const sym = card.getAttribute("data-sym");
        if (sym) { renderS3(sym); setBeginnerStep("s3"); }
      });
    });
  }
  void shortHtml;
  // K1: the "Open the Map — step 2" button is gone with its markup, so its wiring
  // goes with it. The treemap is still reachable - Step 5 routes Explore -> Map to
  // the same renderHeatmap the Pro map view uses.

  // A.1: Tonight's rows are the card component's output — stamp the tags here.
  applyExplain(container);
}

function renderS3(symbol) {
  const container = document.getElementById("screen-s3");
  if (!container) return;
  let r = null;
  const rows = allActiveRows();
  if (symbol) r = rows.find((x) => x.s === symbol);
  if (!r && DATA.s1 && DATA.s1.newSetups && DATA.s1.newSetups.length) {
    r = rows.find((x) => x.s === DATA.s1.newSetups[0].s);
  }
  if (!r && rows.length) r = rows[0];
  if (!r) {
    container.innerHTML = `<div style="padding:40px; text-align:center;" class="muted">No stock selected.</div>`;
    return;
  }
  STATE.selectedSymbol = r.s;

  const inWatchlist = STATE.watchlist && STATE.watchlist.includes(r.s);
  const pxStr = (r.px !== null && r.px !== undefined) ? `₹${r.px.toFixed(2)}` : "—";
  const chgStr = r.c == null ? "—" : `${r.c >= 0 ? "+" : ""}${r.c.toFixed(2)}%`;
  const chgClass = r.c == null ? "" : ((r.c >= 0) ? "up" : "down");

  // §6.2: the story screen LEADS with the consequence line — the same
  // makeConsequenceLines()/g1PlanFor() the card uses (one implementation, ui/js/card.js
  // over ui/js/levels.js), so the top line and the card can never disagree. The
  // generated narrative sentences that used to live here restated the header and are
  // deleted (guide §6.1, "Stock Story restates the header").
  const planS3Top = (typeof g1PlanFor === "function") ? g1PlanFor(r) : null;
  const conseqS3 = (typeof makeConsequenceLines === "function") ? (((makeConsequenceLines(r, planS3Top, {}) || {}).conseq) || "") : "";

  // Phase 2b: the Stock Story plan box reads the ONE helper (it used to hand-roll
  // entry + 2.5×risk here), and it shows the stop-band verdict honestly.
  let planHtml = "";
  const lvS3 = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
  if (lvS3) {
    const bandCopyS3 = window.planStopBandCopy(lvS3);
    // P3-85: the story's Entry Trigger is a published buy level — it comes from
    // the ONE reader, so a crossed trigger shows the un-crossed re-arm level.
    const buyS3 = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lvS3) : null;
    const entryValS3 = (buyS3 && buyS3.crossed)
      ? (buyS3.kind === "re-arm" ? `Re-arms above ₹${buyS3.level.toFixed(1)}` : "No entry tonight")
      : `Above ₹${lvS3.pivot.toFixed(1)}`;
    const entryNoteS3 = (buyS3 && buyS3.crossed)
      ? `trigger ₹${lvS3.pivot.toFixed(1)} crossed today${buyS3.kind === "re-arm" ? " — the published level is the re-arm" : "; nothing un-crossed sits above the close"}`
      : ((lvS3.distPct === null ? "price unavailable" : ((typeof window.planDistanceWords === "function") ? window.planDistanceWords(lvS3) : `${Math.abs(lvS3.distPct).toFixed(1)}% ${lvS3.distPct < 0 ? "above trigger" : "below trigger"}`)) + ` · entry state ${lvS3.entryState}`);
    // P3-84: the target cell states the target's TRUE state — never a positive
    // ratio on a target the close has already passed.
    const tStateS3 = (typeof window.planTargetState === "function") ? window.planTargetState(lvS3) : null;
    const targetNoteS3 = lvS3.target === null
      ? (lvS3.targetFlag === "no-overhead" ? "no overhead level found above the entry" : "no structural target found")
      : (tStateS3 && tStateS3.state === "passed" ? "target already passed; R:R unavailable"
        : (tStateS3 && tStateS3.state === "live" && tStateS3.rr !== null ? `R:R ${tStateS3.rr.toFixed(1)}` : "R:R unavailable"));
    planHtml = `
      <div class="s3-plan-box">
        <div class="s3-plan-title">Computed Base Levels (from the published plan)</div>
        <div class="s3-plan-grid">
          <div class="s3-plan-item">
            <div class="s3-plan-k">Entry Trigger</div>
            <div class="s3-plan-v entry">${entryValS3}</div>
            <div class="muted" style="font-size:var(--fs-micro); margin-top:2px;">${entryNoteS3}</div>
          </div>
          <div class="s3-plan-item">
            <div class="s3-plan-k">Stop Loss</div>
            <div class="s3-plan-v stop">Below ₹${lvS3.stop.toFixed(1)}</div>
            <div class="muted" style="font-size:var(--fs-micro); margin-top:2px;">-${lvS3.stopPct.toFixed(1)}% risk${lvS3.stopAdr === null ? "" : ` · ${lvS3.stopAdr.toFixed(1)} ADR ${lvS3.stopBand}`}</div>
          </div>
          <div class="s3-plan-item">
            <div class="s3-plan-k">First Target</div>
            <div class="s3-plan-v target">${lvS3.target === null ? "—" : "₹" + lvS3.target.toFixed(1)}</div>
            <div class="muted" style="font-size:var(--fs-micro); margin-top:2px;">${targetNoteS3}</div>
          </div>
        </div>
        <div class="muted" style="font-size:var(--fs-micro); margin-top:4px;">${bandCopyS3.tone === "ok" ? bandCopyS3.text : icon("warning", 12) + " " + bandCopyS3.text} · ${lvS3.shares} shares · ${window.planSizingInputsLine(lvS3)}</div>
      </div>
    `;
  } else {
    const whyS3 = (r.planNote && String(r.planNote)) ? String(r.planNote)
      : (r.planFamily ? `${r.planFamily} has no published levels` : "no plan in this row");
    planHtml = `
      <div class="s3-plan-box">
        <div class="s3-plan-title">Computed Base Levels</div>
        <div class="s3-no-plan">${icon("warning", 12)} No published plan — ${htmlEscape(whyS3)}. Never enter without defined risk boundaries.</div>
      </div>
    `;
  }

  let calText = "";
  if (r.epCatalyst || r.setup === "EP" || (r.setups && (r.setups.includes("EP_EVENT") || r.setups.includes("EP_DELAYED") || r.setups.includes("EP")))) {
    calText = "Episodic Pivot (EP): In historical calibration across 126 held sessions, confirmed post-pivot setups demonstrated a 56.1% win rate with +3.8% median forward return.";
  } else if (r.tight || (r.rmv !== null && r.rmv !== undefined && r.rmv <= 15.0)) {
    calText = "Coiled Base (RMV ≤ 15): Tight volatility contraction pattern. In calibration studies, bases under 15 RMV produced the lowest failure rates upon breakout.";
  } else if (r.setup === "PULLBACK" || (r.setups && r.setups.includes("MA_PULLBACK"))) {
    calText = "MA Pullback: 51.4% historical win rate when holding above rising 20-EMA with quiet volume contraction.";
  } else {
    calText = "Standard Momentum Setup: No specific pattern calibration for this exact configuration — treat as uncalibrated and maintain disciplined risk.";
  }

  let watchouts = [];
  if (r.adtvCr !== null && r.adtvCr < 2.0) {
    watchouts.push(`${icon("warning", 12)} Thin liquidity: ${r.adtvCr !== null && r.adtvCr !== undefined ? "20-day ADTV " + fmtAdtv(r.adtvCr) + " is below the ₹2Cr safety threshold" : "no 20-day ADTV yet (young listing)"} — slippage risk elevated on this name.`);
  }
  if (lvS3 && lvS3.entryState !== "at" && lvS3.distPct !== null && lvS3.distPct < 0) {
    watchouts.push(`${icon("warning", 12)} Extended: price is already ${lvS3.distAdr !== null ? Math.abs(lvS3.distAdr).toFixed(1) + " ADR (" : ""}${Math.abs(lvS3.distPct).toFixed(1)}%${lvS3.distAdr !== null ? ")" : ""} past the trigger — entry state ${lvS3.entryState}. Chasing extended stocks historically halves trade expectancy.`);
  }
  if (r.circuit === "UC_RISK") {
    watchouts.push(`${icon("warning", 12)} Upper circuit risk: Price is near or at upper circuit limit. Liquidity locks may restrict exit executions.`);
  }
  if (r.fno) {
    watchouts.push(`${icon("info", 12)} Segment: F&O enabled stock (can be hedged or shorted with standardized derivatives contracts).`);
  } else {
    watchouts.push(`${icon("info", 12)} Segment: Cash market stock (delivery or intraday only).`);
  }

  let watchoutsHtml = watchouts.map((w) => `<div class="s3-watchout-item">${w}</div>`).join("");

  container.innerHTML = `
    <div class="s3-card">
      <div class="s3-consequence" title="the money at stake, from the one trade-plan implementation (ui/js/levels.js) — never a second copy of the arithmetic">${conseqS3}</div>

      <div class="s3-card-full" data-symbol="${htmlEscape(r.s)}">${renderStockCard(r, { mode: "beginner", density: STATE.density })}</div>

      <div class="s3-chart-wrap">
        <canvas id="s3-luxcanvas" class="s3-canvas"></canvas>
        <button type="button" class="btn-cw-expand" onclick="openChartWorkspace(STATE.selectedSymbol)" style="position:absolute; top:8px; right:8px; z-index:10;">${icon("expand", 12)} Expand Interactive Chart</button>
      </div>

      <div class="s3-history-box">
        <div class="s3-history-title">Historical Evidence (Calibration Engine)</div>
        <div class="s3-history-text">${calText}</div>
      </div>

      ${planHtml}

      <div class="s3-watchouts-box">
        <div class="s3-watchouts-title">Risk Watch-outs & Guardrails</div>
        ${watchoutsHtml}
      </div>

      <div class="s3-actions-bar">
        <button type="button" class="s3-btn" id="s3-btn-back-map">${icon("caret-left", 12)} Back to Map (S2)</button>
        <div style="display:flex; gap:10px;">
          <button type="button" class="s3-btn s3-btn-watch ${inWatchlist ? 'active' : ''}" id="s3-btn-toggle-watch">
            ${icon("star", 12)} ${inWatchlist ? 'In Watchlist' : 'Add to Watchlist'}
          </button>
          <button type="button" class="s3-btn s3-btn-primary" id="s3-btn-goto-s4">Go to Watchlist & Calculator (S4) ${icon("caret-right", 12)}</button>
        </div>
      </div>
    </div>
  `;

  setTimeout(() => drawS3PlanChart(r), 20);

  // the card's own row actions live inside the same component (Phase 3): wire them
  // here so the story screen and the radar behave identically.
  const s3CardHost = container.querySelector(".s3-card-full");
  if (s3CardHost) {
    try { mountMiniCandles(s3CardHost, r); } catch (_) { /* candles are never fatal */ }
    try { scWireActions(s3CardHost, r, { mode: "beginner" }); } catch (_) { /* actions are never fatal */ }
  }
  document.getElementById("s3-btn-back-map").addEventListener("click", () => setBeginnerStep("s2"));
  document.getElementById("s3-btn-goto-s4").addEventListener("click", () => setBeginnerStep("s4"));
  const btnWatch = document.getElementById("s3-btn-toggle-watch");
  btnWatch.addEventListener("click", () => {
    if (!STATE.watchlist) STATE.watchlist = [];
    const idx = STATE.watchlist.indexOf(r.s);
    if (idx >= 0) {
      STATE.watchlist.splice(idx, 1);
    } else {
      STATE.watchlist.push(r.s);
    }
    try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch(e) {}
    renderS3(r.s);
  });

  // U4: shadow AI read — appended at the true end of renderS3 (in scope: container, symbol, r)
  try { container.insertAdjacentHTML("beforeend", visionBlockHtml(symbol || (r && r.s))); } catch (e) {}
  // G10: surveillance + large-print intel (absent = absent)
  try { container.insertAdjacentHTML("beforeend", intelBlockHtml(symbol || (r && r.s))); } catch (e) {}
  // A.1: the story card is the same component — stamp its tags and meters.
  applyExplain(container);
}

// The levels-only panel: drawn when a name has no candles in this payload. Every
// number is the plan's own (ui/js/levels.js via computeLevels) — no synthetic bars,
// no invented axis, and the caption names the missing input.
function drawS3LevelsOnly(ctx, r, cssW, cssH) {
  const lv = (typeof computeLevels === "function") ? computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct }) : null;
  ctx.textAlign = "left";
  if (!lv) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px -apple-system,BlinkMacSystemFont,sans-serif";
    ctx.fillText("no candles and no published plan for " + ((r && r.s) || "this name") + " in this payload — nothing is drawn rather than a placeholder", 14, cssH / 2);
    return;
  }
  const marks = [
    { k: "target", v: lv.target, c: "#38bdf8" },
    { k: "trigger", v: lv.pivot, c: "#4cc2ff" },
    { k: "stop", v: lv.stop, c: "#f0616d" },
    { k: "price", v: (r && r.px !== null && r.px !== undefined) ? r.px : null, c: "#e6edf3" }
  ].filter((m) => m.v !== null && m.v !== undefined && isFinite(m.v));
  const lo = Math.min.apply(null, marks.map((m) => m.v));
  const hi = Math.max.apply(null, marks.map((m) => m.v));
  const span = (hi - lo) || 1;
  const pad = 52, w = Math.max(40, cssW - pad - 20);
  marks.forEach((m) => {
    const y = cssH - 40 - ((m.v - lo) / span) * Math.max(20, cssH - 90);
    ctx.strokeStyle = m.c;
    ctx.globalAlpha = 0.85;
    ctx.beginPath();
    ctx.moveTo(pad, y);
    ctx.lineTo(pad + w, y);
    ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = m.c;
    ctx.font = "11px -apple-system,BlinkMacSystemFont,sans-serif";
    ctx.fillText(m.k + " ₹" + Number(m.v).toFixed(1), pad + 2, y - 4);
  });
  ctx.fillStyle = "#94a3b8";
  ctx.font = "11px -apple-system,BlinkMacSystemFont,sans-serif";
  ctx.fillText("no candles for " + ((r && r.s) || "this name") + " in this payload — the plan's own levels are drawn instead (entry ₹" +
    lv.pivot.toFixed(1) + " · stop ₹" + lv.stop.toFixed(1) + (lv.target === null ? " · target —" : " · target ₹" + lv.target.toFixed(1)) + ")", pad, cssH - 12);
}

function drawS3PlanChart(r) {
  const canvas = document.getElementById("s3-luxcanvas");
  if (!canvas) return;
  canvas.style.cursor = "pointer";
  canvas.title = "Click to open expanded interactive chart workspace";
  canvas.onclick = () => openChartWorkspace(r.s);
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 900, cssH = canvas.clientHeight || 280;
  canvas.width = Math.round(cssW * dpr);
  canvas.height = Math.round(cssH * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  // §6.2: the chart is ALWAYS drawn — candles when the payload carries them (the
  // candle store first, exactly like the card), the plan's own levels when it does
  // not, and an honest reason when neither exists. The old line ("chart appears once
  // this stock carries a published setup") was the dead end the guide deleted.
  const candles = (typeof getStockCandles === "function") ? getStockCandles(r) : ((r && r.candles) ? r.candles : []);
  if (!r || !candles || !candles.length) {
    drawS3LevelsOnly(ctx, r, cssW, cssH);
    return;
  }
  const n = candles.length;
  if (n === 0) return;

  const closes = candles.map((c) => c[3]);
  function calcEma(series, span) {
    const k = 2 / (span + 1);
    let ema = series[0];
    const res = [ema];
    for (let i = 1; i < series.length; i++) {
      ema = series[i] * k + ema * (1 - k);
      res.push(ema);
    }
    return res;
  }
  const ema10 = calcEma(closes, 10);
  const ema20 = calcEma(closes, 20);

  // Phase 2b: the story chart's plan lines come from the ONE helper — the structural
  // target, not entry + 2.5×risk (which was hand-copied here).
  const lvStory = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
  const hasBase = !!lvStory;
  const entryPx = hasBase ? lvStory.pivot : null;
  const stopPx = hasBase ? lvStory.stop : null;
  const targetPx = (hasBase && lvStory.target !== null) ? lvStory.target : null;

  let minP = Math.min(...candles.map((c) => c[2]));
  let maxP = Math.max(...candles.map((c) => c[1]));
  if (hasBase) {
    if (targetPx > maxP) maxP = targetPx;
    if (stopPx < minP) minP = stopPx;
  }
  const pRange = (maxP - minP) || 1.0;
  const padP = pRange * 0.08;
  const topP = maxP + padP;
  const botP = Math.max(0.01, minP - padP);

  const priceH = cssH * 0.75;
  const gapH = 6;
  const volH = cssH - priceH - gapH;
  const leftPad = 10;
  const rightPad = 70;
  const plotW = cssW - leftPad - rightPad;

  const yPrice = (p) => priceH - ((p - botP) / (topP - botP)) * priceH;

  if (hasBase) {
    const yEntry = yPrice(entryPx);
    const yStop = yPrice(stopPx);
    const hasTarget = targetPx !== null;
    const yTarget = hasTarget ? yPrice(targetPx) : yEntry;

    if (hasTarget) {
      ctx.fillStyle = "rgba(16, 185, 129, 0.08)";
      ctx.fillRect(leftPad, yTarget, plotW, Math.max(2, yEntry - yTarget));
    }

    ctx.fillStyle = "rgba(239, 68, 68, 0.08)";
    ctx.fillRect(leftPad, yEntry, plotW, Math.max(2, yStop - yEntry));

    ctx.save();
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 4]);

    if (hasTarget) {
      ctx.strokeStyle = "#38bdf8";
      ctx.beginPath(); ctx.moveTo(leftPad, yTarget); ctx.lineTo(leftPad + plotW, yTarget); ctx.stroke();
    }

    ctx.strokeStyle = "#34d399";
    ctx.beginPath(); ctx.moveTo(leftPad, yEntry); ctx.lineTo(leftPad + plotW, yEntry); ctx.stroke();

    ctx.strokeStyle = "#f87171";
    ctx.beginPath(); ctx.moveTo(leftPad, yStop); ctx.lineTo(leftPad + plotW, yStop); ctx.stroke();
    ctx.restore();

    ctx.font = "bold 9px -apple-system, sans-serif";
    if (hasTarget) {
      ctx.fillStyle = "#38bdf8";
      ctx.fillText(`TARGET ₹${targetPx.toFixed(1)}`, leftPad + 6, Math.max(12, yTarget - 3));
    } else {
      ctx.fillStyle = "#64748b";
      ctx.fillText("TARGET — none found", leftPad + 6, Math.max(12, yEntry - 14));
    }

    ctx.fillStyle = "#34d399";
    ctx.fillText(`ENTRY ₹${entryPx.toFixed(1)}`, leftPad + 6, Math.max(12, yEntry - 3));

    ctx.fillStyle = "#f87171";
    ctx.fillText(`STOP ₹${stopPx.toFixed(1)}`, leftPad + 6, Math.max(12, yStop - 3));
  }

  ctx.strokeStyle = "rgba(255, 255, 255, 0.06)";
  ctx.lineWidth = 0.8;
  ctx.fillStyle = "#64748b";
  ctx.font = "9px -apple-system, sans-serif";
  const steps = 4;
  for (let i = 0; i <= steps; i++) {
    const p = botP + (i / steps) * (topP - botP);
    const y = yPrice(p);
    ctx.beginPath();
    ctx.moveTo(leftPad, y);
    ctx.lineTo(leftPad + plotW, y);
    ctx.stroke();
    ctx.fillText(p >= 100 ? p.toFixed(1) : p.toFixed(2), leftPad + plotW + 6, y + 3);
  }

  const maxV = Math.max(...candles.map((c) => c[4])) || 1;
  const yVol = (v) => cssH - (v / maxV) * (volH - 2);

  const candleW = Math.max(3, Math.min(12, (plotW / n) * 0.65));
  const stepX = plotW / n;

  for (let i = 0; i < n; i++) {
    const [o, h, l, c, v] = candles[i];
    const cx = leftPad + (i + 0.5) * stepX;
    const isUp = c >= o;
    const color = isUp ? "#10b981" : "#ef4444";

    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx, yPrice(h));
    ctx.lineTo(cx, yPrice(l));
    ctx.stroke();

    const yO = yPrice(o), yC = yPrice(c);
    const bodyTop = Math.min(yO, yC);
    const bodyH = Math.max(1.5, Math.abs(yC - yO));
    ctx.fillStyle = color;
    ctx.fillRect(cx - candleW / 2, bodyTop, candleW, bodyH);

    const vy = yVol(v);
    ctx.fillStyle = isUp ? "rgba(16, 185, 129, 0.45)" : "rgba(239, 68, 68, 0.45)";
    ctx.fillRect(cx - candleW / 2, vy, candleW, cssH - vy);
  }

  ctx.lineWidth = 1.2;
  ctx.strokeStyle = "#38bdf8";
  ctx.beginPath();
  for (let i = 0; i < n; i++) {
    const cx = leftPad + (i + 0.5) * stepX;
    const cy = yPrice(ema10[i]);
    if (i === 0) ctx.moveTo(cx, cy); else ctx.lineTo(cx, cy);
  }
  ctx.stroke();

  ctx.strokeStyle = "#f59e0b";
  ctx.beginPath();
  for (let i = 0; i < n; i++) {
    const cx = leftPad + (i + 0.5) * stepX;
    const cy = yPrice(ema20[i]);
    if (i === 0) ctx.moveTo(cx, cy); else ctx.lineTo(cx, cy);
  }
  ctx.stroke();

  ctx.font = "9px -apple-system, sans-serif";
  ctx.textAlign = "right";
  ctx.fillStyle = "#38bdf8"; ctx.fillText("— 10-EMA", leftPad + plotW - 70, 14);
  ctx.fillStyle = "#f59e0b"; ctx.fillText("— 20-EMA", leftPad + plotW - 10, 14);
  ctx.textAlign = "left";
}

// U4: vision-read shadow block — SHADOW-labelled, never gates anything
function visionBlockHtml(sym) {
  const v = DATA.vision;
  if (!v || !v.bySymbol || !v.bySymbol[sym]) return "";
  const a = v.bySymbol[sym];
  const stale = v.sessionDate && DATA.session && (new Date(DATA.session) - new Date(v.sessionDate)) > 5 * 86400000;
  const counters = (a.counterEvidence || []).map((c) => `<li>${c}</li>`).join("");
  return `
    <details class="vision-shadow">
      <summary>AI chart read (SHADOW — informational, never gates) ${stale ? '<span class="vision-stale">read on ' + v.sessionDate + ' — stale</span>' : ''}</summary>
      <div class="vision-shadow-body">
        <div class="vision-meta">model: ${a.model || "?"} · read: ${v.sessionDate} · mode: ${a.mode || "SHADOW"} · attention: <b>${a.attention || "—"}</b></div>
        <div class="vision-summary">${a.summary || "—"}</div>
        ${counters ? `<div class="vision-counter-title">Counter-evidence (what would break it):</div><ul class="vision-counter">${counters}</ul>` : ""}
      </div>
    </details>`;
}

// Days on the list: counted from the published track-record days embedded in this
// payload (payload.trackRecord.days[].entries[].s). The count is CONSECUTIVE from
// the newest published day back; a symbol the record does not carry is not guessed
// — the caller renders a dash plus this reason. Nothing here is inferred from the
// fact that a name is in the local watchlist.
function watchDaysOnList(sym) {
  try {
    const tr = (typeof DATA !== "undefined" && DATA && DATA.trackRecord) ? DATA.trackRecord : null;
    const daysRaw = (tr && Array.isArray(tr.days)) ? tr.days.concat(Array.isArray(tr.reconstructed_days) ? tr.reconstructed_days : []) : [];
    if (!daysRaw.length) return { reason: "this payload has no published track-record days (payload.trackRecord)" };
    // the v1 published slice keys the day as "d"; the schema-3 blob keys it "date"
    const days = daysRaw
      .filter((d) => d && (d.date || d.d) && Array.isArray(d.entries))
      .map((d) => ({ date: String(d.date || d.d), has: d.entries.some((e) => e && e.s === sym) }))
      .sort((a, b) => (a.date < b.date ? 1 : (a.date > b.date ? -1 : 0)));
    if (!days.length) return { reason: "the published days in this payload carry no entries" };
    let consecutive = 0;
    for (const d of days) { if (d.has) consecutive++; else break; }
    return {
      consecutive: consecutive,
      days: days.filter((d) => d.has).length,
      publishedDays: days.length,
      recordEnd: days[0].date
    };
  } catch (_) { return { reason: "the track record could not be read" }; }
}

function renderS4() {
  const container = document.getElementById("screen-s4");
  if (!container) return;

  // K6 (Desk V2 handoff 2026-09-26, Step 1). The Watchlist screen's old card design
  // is DELETED. Desk V2 §: s4 becomes Explore -> All setups with a Watch filter, and
  // until Step 5 wires that, s4 says so in one line.
  // WHY AN EARLY RETURN RATHER THAN DELETING THE FUNCTION: renderS4 still owns the
  // position-size calculator wiring (~120 lines below, #s4-calc-*, #s4-guardrail-note)
  // which Step 6 rewires into the Positions engine. Deleting the whole function would
  // orphan that code; the spec asks for the CONTENT gone, not the function.
  // The old markup is still built by the code below, so it is not rendered at all -
  // container.innerHTML is replaced and the function returns before reaching it.
  container.innerHTML =
    '<div class="s1-next-bar"><div class="muted" style="padding:18px 4px; font-size:var(--fs-body);">' +
    "Watchlist moves to Explore &rsaquo; All setups (Watch filter)." +
    "</div></div>";
  return;
  /* eslint-disable no-unreachable */
  // ---- everything below is the OLD Watchlist design, retained but unreachable ----

  const rows = allActiveRows();
  let watchSyms = STATE.watchlist || [];
  if (!watchSyms.length && DATA.s1 && DATA.s1.newSetups) {
    watchSyms = DATA.s1.newSetups.slice(0, 6).map((x) => x.s);
  }

  const watchRows = watchSyms.map((s) => rows.find((x) => x.s === s)).filter(Boolean);

  // U5: transition chips + gone footnote; U1: outcome strip; U2: heat line
  const transChip = (t) => !t ? "" : `<span class="trans-chip trans-${t}" title="vs yesterday's shortlist">${t}</span>`;
  const goneList = DATA.transitionsGone || [];
  const goneFoot = goneList.length ? `<div class="s4-gone-foot" style="font-size:var(--fs-micro); color:#94a3b8; margin:4px 0 8px 0;">left the shortlist tonight: ${goneList.join(", ")}</div>` : "";
  const oc = DATA.outcomes || {};
  const outcomesHtml = (oc && !oc.insufficient && oc.last20 && oc.last20.n >= 5) ? `
      <div class="s4-outcomes" title="${oc.definition || ""}">
        <div class="s4-outcomes-title">OWN RECORD — published setup tags, graded (entry-at-trigger, 5-session stop)</div>
        <div class="s4-outcomes-line">Last ${oc.last20.n} calls: <b>${oc.last20.win} win</b> · <b>${oc.last20.stopped} stopped</b> · ${oc.last20.flat} flat (${oc.last20.winPct}% win)${oc.pending ? ` · ${oc.pending} too recent to grade` : ""}</div>
        ${Object.entries(oc.families || {}).filter(([f, a]) => a.n >= 10).map(([f, a]) => `<span class="s4-outcomes-fam">${f}: ${a.winPct}% win (n=${a.n})</span>`).join(" ")}
      </div>` : (oc && oc.displayText ? `<div class="s4-outcomes" style="opacity:0.75;"><div class="s4-outcomes-line">${oc.displayText}</div></div>` : "");

  // §6.2: the same row grammar as Tonight — the ONE card component in word mode —
  // plus days on the list and the two flags. Both flags are states the payload
  // already computes: "ran away" is the plan's own chase verdict (entry state
  // "wait" from ui/js/levels.js), "went stale" is 20 published sessions on the list
  // with the trigger still unmet (20 = the ADR/rVol baseline window this app already
  // uses, so no new band is invented).
  const rowsHtml = watchRows.map((r) => {
    const lvRow = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
    const dol = watchDaysOnList(r.s);
    const flags = [];
    if (lvRow && lvRow.entryState === "wait") {
      const past = (lvRow.distAdr !== null && lvRow.distAdr !== undefined) ? Math.abs(lvRow.distAdr).toFixed(1) : "—";
      flags.push({
        k: "ran away",
        cls: "s4-flag-ran",
        t: "price is " + past + " ADR past the trigger — past the family's chase band, so the plan waits for a pullback or a new base and re-arms above ₹" + lvRow.pivot.toFixed(1)
      });
    }
    // "went stale": the trigger is still unmet after the app's own 20-session window
    // (the ADR/rVol baseline window) — and, when the embedded record holds fewer than
    // 20 published days, after EVERY published day it does hold (>= 2). The tooltip
    // says which case applied and the exact n, so the flag never implies more history
    // than the payload actually carries.
    if (dol.consecutive !== undefined && lvRow && lvRow.entryState === "wait" && dol.consecutive >= 2) {
      if (dol.consecutive >= 20) {
        flags.push({
          k: "went stale",
          cls: "s4-flag-stale",
          t: "on the list " + dol.consecutive + " consecutive published sessions (the app's own 20-session window) and the trigger is still unmet"
        });
      } else if (dol.consecutive >= dol.publishedDays) {
        flags.push({
          k: "went stale",
          cls: "s4-flag-stale",
          t: "on the list for every one of the " + dol.publishedDays + " published sessions in this payload's record (ends " + dol.recordEnd + ") and the trigger is still unmet — the record is shorter than the 20-session window"
        });
      }
    }
    const daysTxt = (dol.consecutive !== undefined)
      ? "on list " + dol.consecutive + " consecutive published session" + (dol.consecutive === 1 ? "" : "s") + " · " + dol.days + " of " + dol.publishedDays + " record days · record ends " + dol.recordEnd
      : "on list — (" + dol.reason + ")";
    return `
      <div class="s4-row" data-symbol="${r.s}">
        <div class="s4-row-card" data-symbol="${r.s}">${renderStockCard(r, { mode: "beginner", density: STATE.density })}</div>
        <div class="s4-row-meta">
          <span class="s4-days" title="counted from the published track-record days embedded in this payload (payload.trackRecord.days) — a name the record does not carry shows a dash and the reason, never an estimate">${daysTxt}</span>
          ${flags.map((f) => `<span class="s4-flag ${f.cls}" title="${htmlEscape(f.t)}">${f.k}</span>`).join("")}
        </div>
      </div>`;
  }).join("");

  const optionsHtml = watchRows.map((r) => `<option value="${r.s}">${r.s} (₹${r.px ? r.px.toFixed(1) : "—"})</option>`).join("");

  container.innerHTML = `
    <div class="s4-container">
      <div class="s4-header">
        <div class="s4-title">Pre-Market Action Checklist (${watchRows.length} names${(STATE.watchlist && STATE.watchlist.length) ? "" : " \u00b7 nothing saved yet, showing the first " + watchRows.length + " of tonight's shortlist"})</div>
        <button type="button" class="btn" id="btn-print-s4" style="background:#1e293b; border:1px solid #3b82f6; color:#60a5fa; border-radius:4px; padding:4px 12px; font-weight:700; cursor:pointer;">${icon("printer", 12)} Print Morning Checklist</button>
      </div>

      <div class="s4-rows">
        ${rowsHtml || '<div class="muted" style="padding:12px 0;">No names yet — add one with the Watch button on any card, or from the Stock Story screen.</div>'}
      </div>

      ${outcomesHtml}
      ${goneFoot}
      <div id="s4-heat" class="s4-heat" title="combined risk of the ticked names vs the 6%-of-capital ceiling">Tick names to see combined risk (heat).</div>
      <div class="s4-calc-box">
        <div class="s4-calc-title">Position-Sizing Math (your capital &amp; risk settings — arithmetic, not advice)</div>
        <div class="s4-calc-grid">
          <div class="s4-calc-field">
            <label>Trading Capital (₹)</label>
            <input type="number" id="s4-calc-capital" value="${SIZING_INPUTS.capital.raw}" step="10000">
          </div>
          <div class="s4-calc-field">
            <label>Risk Per Trade (%)</label>
            <input type="number" id="s4-calc-risk" value="${SIZING_INPUTS.riskPct.raw}" step="0.5" min="0.1" max="10">
          </div>
          <div class="s4-calc-field">
            <label>Select Setup Stock</label>
            <select id="s4-calc-stock">
              ${optionsHtml || '<option value="">(No watchlist stocks)</option>'}
            </select>
          </div>
        </div>

        <div class="s4-calc-grid">
          <div class="s4-calc-field">
            <label>Entry Price (₹)</label>
            <input type="number" id="s4-calc-entry" step="0.5">
          </div>
          <div class="s4-calc-field">
            <label>Stop Loss Price (₹)</label>
            <input type="number" id="s4-calc-stop" step="0.5">
          </div>
        </div>

        <div class="s4-calc-results" id="s4-calc-results">
          <div class="s4-res-item">
            <span class="s4-res-k">Max Risk Amount</span>
            <span class="s4-res-v" id="s4-res-risk-amt" style="color:#f87171;">₹0</span>
          </div>
          <div class="s4-res-item">
            <span class="s4-res-k">Qty at your risk setting</span>
            <span class="s4-res-v" id="s4-res-shares">0 qty</span>
          </div>
          <div class="s4-res-item">
            <span class="s4-res-k">Total Position Value</span>
            <span class="s4-res-v" id="s4-res-total-val">₹0</span>
          </div>
          <div class="s4-res-item">
            <span class="s4-res-k">% of Total Capital</span>
            <span class="s4-res-v" id="s4-res-pct-cap">0%</span>
          </div>
        </div>
        <div class="s4-guardrail-note" id="s4-guardrail-note"></div>
      </div>
    </div>
  `;

  document.getElementById("btn-print-s4").addEventListener("click", () => window.print());

  // the row cards are the real component: same actions, same wiring as Tonight.
  container.querySelectorAll(".s4-row-card").forEach((el) => {
    const sym = el.getAttribute("data-symbol");
    const row = sym ? allActiveRows().find((x) => x.s === sym) : null;
    if (row) {
      try { mountMiniCandles(el, row); } catch (_) { /* candles are never fatal */ }
      try { scWireActions(el, row, { mode: "beginner" }); } catch (_) { /* actions are never fatal */ }
    }
  });

  function updateSizing() {
    const capitalText = document.getElementById("s4-calc-capital").value;
    const riskText = document.getElementById("s4-calc-risk").value;
    const entry = parseFloat(document.getElementById("s4-calc-entry").value) || 0;
    const stop = parseFloat(document.getElementById("s4-calc-stop").value) || 0;

    commitSizingInput("capital", capitalText, false);
    commitSizingInput("riskPct", riskText, false);
    const capital = STATE.capital;
    const riskPct = STATE.riskPct;

    const maxRiskAmt = capital !== null && riskPct !== null ? capital * (riskPct / 100) : null;
    const lvS4 = computeLevels({ pivot: entry, stop, capital, riskPct, maxExpPct: 100 }); // W15-D7
    // B3 / Phase 2b: ONE size formula. This panel used to re-derive
    // shares = floor(maxRisk / riskPerShare) locally — a second copy of the
    // helper's arithmetic. It reads the helper's own values (shares, the risk
    // actually taken, the entry the plan is priced at, and what binds).
    const s4PlanValid = entry > stop && stop > 0 && !!lvS4;
    const shares = s4PlanValid && lvS4.stopBand !== "refuse" ? lvS4.shares : 0;
    const sizingAllowed = maxRiskAmt !== null && s4PlanValid && lvS4.stopBand !== "refuse";
    const totalVal = sizingAllowed ? shares * lvS4.entryPrice : null;
    const pctCap = sizingAllowed ? (totalVal / capital) * 100 : null;
    const riskTaken = lvS4 ? lvS4.riskRupees : 0;

    document.getElementById("s4-res-risk-amt").textContent = maxRiskAmt === null ? "Withheld" : `₹${Math.round(maxRiskAmt).toLocaleString("en-IN")}`;
    document.getElementById("s4-res-shares").textContent = sizingAllowed ? `${shares.toLocaleString("en-IN")} shares` : "Withheld";
    document.getElementById("s4-res-total-val").textContent = totalVal === null ? "Withheld" : `₹${Math.round(totalVal).toLocaleString("en-IN")}`;
    document.getElementById("s4-res-pct-cap").textContent = pctCap === null ? "Withheld" : `${pctCap.toFixed(1)}%`;

    const noteEl = document.getElementById("s4-guardrail-note");
    const bandCopyS4 = lvS4 && lvS4.stopBand !== "refuse" ? window.planStopBandCopy(lvS4) : null;
    const bandLine = bandCopyS4 ? `<br>${bandCopyS4.tone === "ok" ? bandCopyS4.text : icon("warning", 12) + " " + bandCopyS4.text} · binding: ${lvS4.binding}${lvS4.stopAdr === null ? "" : ` · stop ${lvS4.stopAdr.toFixed(1)} ADR`}` : "";
    if (lvS4 && lvS4.stopBand === "refuse") {
      noteEl.textContent = lvS4.refuseReason;
      noteEl.style.display = "block";
    } else if (pctCap !== null && pctCap > 30) {
      noteEl.innerHTML = `${icon("warning", 12)} <b>Concentration Guardrail:</b> This position is ${pctCap.toFixed(1)}% of capital, above the 30% single-stock cap the guardrail checks against.${bandLine}`;
      noteEl.style.display = "block";
    } else if (pctCap !== null && pctCap > 0) {
      noteEl.innerHTML = `${icon("check", 12)} <b>Safe Allocation:</b> Position size is ${pctCap.toFixed(1)}% of your ₹${capital.toLocaleString("en-IN")} account, risking ₹${Math.round(riskTaken).toLocaleString("en-IN")} of the ₹${Math.round(maxRiskAmt).toLocaleString("en-IN")} budget (${riskPct}%).${bandLine}`;
      noteEl.style.display = "block";
    } else if (bandLine) {
      noteEl.innerHTML = `${icon("warning", 12)} No tradeable size at these levels.${bandLine}`;
      noteEl.style.display = "block";
    } else {
      noteEl.style.display = "none";
    }
  }

  const stockSelect = document.getElementById("s4-calc-stock");
  function syncSelectedStock() {
    const sym = stockSelect.value;
    const selRow = watchRows.find((x) => x.s === sym);
    if (selRow) {
      const entryInp = document.getElementById("s4-calc-entry");
      const stopInp = document.getElementById("s4-calc-stop");
      // Phase 2b: prefill from the same plan the panel sizes (was the store box).
      const selLv = computeLevels(selRow, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: 100 });
      if (selLv) {
        entryInp.value = selLv.pivot.toFixed(1);
        stopInp.value = selLv.stop.toFixed(1);
      } else if (selRow.px) {
        entryInp.value = selRow.px.toFixed(1);
        stopInp.value = (selRow.px * 0.95).toFixed(1);
      }
      updateSizing();
    }
  }

  stockSelect.addEventListener("change", syncSelectedStock);
  document.getElementById("s4-calc-capital").addEventListener("input", updateSizing);
  document.getElementById("s4-calc-risk").addEventListener("input", updateSizing);
  document.getElementById("s4-calc-entry").addEventListener("input", updateSizing);
  document.getElementById("s4-calc-stop").addEventListener("input", updateSizing);

  if (watchRows.length) {
    syncSelectedStock();
  }
  // A.1: Watchlist rows reuse the card component — stamp its tags and meters.
  applyExplain(container);
}

function populateBeginnerFilters() {
  const bSecEl = document.getElementById("b-filter-sector");
  if (!bSecEl) return;
  bSecEl.innerHTML = '<option value="">All Sectors</option>';
  const secs = Array.from(new Set(DATA.rows.map((r) => r.sector).filter(Boolean))).sort();
  for (const s of secs) {
    if (!s.startsWith("(") && s !== "Exchange Traded Funds") {
      const opt = document.createElement("option");
      opt.value = s;
      opt.textContent = s;
      bSecEl.appendChild(opt);
    }
  }
}

// A5 (2026-09-22): STATIC ranked strips. The moving marquee is gone — it was a moving
// click target and perpetual motion. Rank metric is unchanged (20-day group RS, the
// `groupRs` the marquee sorted on): top RANK_STRIP_TOP shown, the expander reveals the
// rest of the ranked list. Pills stay `.ticker-pill`, so the drill-down handler below
// is untouched, and nothing is duplicated any more (the marquee rendered every pill twice).
const RANK_STRIP_TOP = 8;
const RANK_STRIP_OPEN = { "ind-ticker": false, "sub-ticker": false };

function findByCardId(name) {
  return document.querySelector(`[id="card-${CSS.escape(name)}"]`)
    || document.querySelector(`[id="card-${CSS.escape(encodeURIComponent(name))}"]`);
}
/** Paint (or remove) the strata legend on the card views. CALLED AFTER the card
 *  render — on the classic/cards paths the `.chips` containers do not exist before
 *  it, so calling this earlier silently no-ops (measured 2026-09-26, twice: the
 *  legend never appeared while every suite stayed green).
 *
 *  The cards view has no wrapper of its own (no #cards-wrap / #cardsview /
 *  #cardswrap exist — chips are appended straight into each industry card's `.chips`
 *  div at app.js:5309), so the legend is parented to the first `.chips` element's
 *  parent. The element is created once and its contents set once (data-built), so a
 *  re-render never duplicates it. */
function paintStrataLegend() {
  // Card hero redesign (owner 2026-09-28): the standalone legend banner ("top: today
  // · strips: 5 days | 1 month · a green tile with red strips …") was one more boxed
  // row cluttering the card hero. That same text now lives in the small `?` tooltip
  // app.js's card-render loop puts on each card's flag (.cardhead-help), so this
  // function only removes any leftover banner from a previous render and stops.
  const el = document.getElementById("strata-legend");
  if (el) el.remove();
}

function renderTickers() {
  const showStrip = STATE.view === "cards" || STATE.view === "matrix";
  const band = document.getElementById("rank-strips");
  if (band) band.hidden = !showStrip;
  const mk = (wrapId, trackId, moreId, items) => {
    const wrap = document.getElementById(wrapId);
    const track = document.getElementById(trackId);
    if (!wrap || !track) return;
    if (!showStrip || !items.length) { wrap.hidden = true; return; }
    wrap.hidden = false;
    const ranked = items.slice().sort((a, b) => (b.groupRs || 0) - (a.groupRs || 0));
    const open = !!RANK_STRIP_OPEN[wrapId];
    const shown = open ? ranked : ranked.slice(0, RANK_STRIP_TOP);
    track.innerHTML = "";
    shown.forEach((t, i) => {
      const rs = (t.groupRs !== undefined && t.groupRs !== null) ? `${t.groupRs >= 0 ? "+" : ""}${t.groupRs.toFixed(1)} vs market` : "";
      const br = (t.breadth !== undefined && t.breadth !== null) ? ` b ${Math.round(t.breadth)}%` : "";
      const el = document.createElement("button");
      el.type = "button";
      el.className = "ticker-pill";
      el.dataset.target = `card-${t.name}`;
      el.title = `#${i + 1} ${t.name}${rs ? ` · ${rs}` : ""}${br} — click to open its overview`;
      el.innerHTML = `<span class="tk-rank">${i + 1}</span><b>${t.name}</b>${rs ? ` <span class="${t.groupRs >= 0 ? "up" : "down"}">${rs}</span>` : ""}${br}`;
      track.appendChild(el);
    });
    const moreBtn = moreId ? document.getElementById(moreId) : null;
    if (moreBtn) {
      const rest = ranked.length - RANK_STRIP_TOP;
      if (rest <= 0) {
        moreBtn.hidden = true;
      } else {
        moreBtn.hidden = false;
        moreBtn.textContent = open ? `show top ${RANK_STRIP_TOP}` : `+${rest} more`;
        moreBtn.setAttribute("aria-expanded", open ? "true" : "false");
        moreBtn.title = open
          ? `Collapse back to the top ${RANK_STRIP_TOP}`
          : `Reveal the other ${rest} ranked ${wrapId === "ind-ticker" ? "industries" : "sub-industries"} (static list — no motion)`;
      }
    }
  };
  const inds = (DATA.industryThemes || []).filter((t) => t && t.name);
  const subs = (DATA.themes || []).filter((t) => t && t.name);
  mk("ind-ticker", "ind-ticker-track", "ind-ticker-more", inds);
  mk("sub-ticker", "sub-ticker-track", "sub-ticker-more", subs);
}

// A5: the "+N more" expander. A real button, so keyboard activation (Enter/Space, which
// arrives as a click with detail === 0) works exactly like a mouse click — no filter here.
document.addEventListener("click", (e) => {
  const moreEl = e.target && e.target.closest ? e.target.closest(".rank-more") : null;
  if (!moreEl) return;
  const stripId = moreEl.dataset.strip;
  if (!stripId) return;
  RANK_STRIP_OPEN[stripId] = !RANK_STRIP_OPEN[stripId];
  renderTickers();
  const back = document.getElementById(moreEl.id);
  if (back && typeof back.focus === "function") back.focus();
});
document.addEventListener("click", (e) => {
  const pillEl = e.target && e.target.closest ? e.target.closest(".ticker-pill") : null;
  if (!pillEl) return;
  const name = (pillEl.dataset.target || "").replace(/^card-/, "");
  let cardEl = findByCardId(name);
  if (!cardEl) {
    // industry-level target: no card id exists — drill into the industry
    // (cards view filters to it; the clear bar gives the way back out)
    const isIndustry = (DATA.industryThemes || []).some((t) => t.name === name);
    if (isIndustry) {
      STATE.industry = name;
      STATE.sector = "";
      populateFilters();
      renderWithFlip();
      updateFilterStatus();
      return;
    }
  }
  if (!cardEl && (STATE.industry || STATE.sector)) {
    STATE.industry = "";
    STATE.sector = "";
    populateFilters();
    renderWithFlip();
    updateFilterStatus();
    cardEl = findByCardId(name);
  }
  if (cardEl) {
    cardEl.scrollIntoView({ behavior: "smooth", block: "start" });
    cardEl.classList.add("flash-theme");
    setTimeout(() => cardEl.classList.remove("flash-theme"), 1600);
  }
});

// ── V1 Phase 5 (§5.1–§5.4): the scatter view's content IS the Breadth Flow ───
// The view button keeps data-view="bubbles" (its label now reads 'flow') and the
// generic .viewmodes binder above only sets STATE.view + calls render(); this is
// the one place the flow is wired. #bubblewrap is handed to ui/js/breadth_flow.js,
// which owns its own DOM inside it. The module is idempotent: an unchanged row set
// only receives setWindow(), so a period click springs instead of rebuilding.
function flowShortlistNames() {
  const read = () => Array.from(document.querySelectorAll("#radarwrap .cand-row[data-sym]"))
    .map((c) => c.getAttribute("data-sym")).filter(Boolean);
  let names = read();
  if (!names.length && typeof renderRadar === "function") {
    // the radar's cards only exist once the radar has rendered — do it on demand
    // so the shortlist toggle always rings real names, never an empty set
    try { renderRadar(); } catch (e) {}
    names = read();
  }
  return names;
}
function renderBreadthFlowView() {
  const wrap = document.getElementById("bubblewrap");
  if (!wrap || typeof renderBreadthFlow !== "function") return;
  renderBreadthFlow(wrap, filteredRows(), {
    window: STATE.period,
    shortlist: flowShortlistNames,
    // §7.1: a particle click hands its page rect back, so the drawer morph starts
    // exactly at the particle (motion.js pageCircleRect).
    onOpen: (sym, origin) => {
      if (origin) { openDrawerMorph(origin, sym); return; }
      if (typeof openDrawer === "function") openDrawer(sym);
    }
  });
  // A.1: the flow module writes its own titles from the registry; this pass only
  // ensures every stamped element has its aria-describedby target.
  try { applyExplain(wrap); } catch (_) { /* copy is never fatal */ }
}

// ── V1 Phase 6 (§6.2/§6.3): the breadth view IS the Breadth Command screen ──
// The button data-view="breadth" sits first in the .viewmodes group (the guide
// places it first after the tape) and the generic .viewmodes binder above only
// sets STATE.view + calls render(); this is the one place the screen is wired.
// #breadthwrap is handed to ui/js/breadth_command.js, which owns its own DOM
// inside it (7 canvases + the lamp row + the scrub/pin affordances). The module
// is idempotent on the payload object, so switching views back does not rebuild
// 253 sessions of instruments — it only re-lays out and repaints.
function renderBreadthCommandView() {
  const wrap = document.getElementById("breadthwrap");
  if (!wrap || typeof renderBreadthCommand !== "function" || !DATA.breadth) return;
  const signalPresentation = document.documentElement.getAttribute("data-theme") === "signal";
  renderBreadthCommand(wrap, DATA.breadth, { gaugeMode: signalPresentation ? "count" : "percent" });
  try { applyExplain(wrap); } catch (_) { /* copy is never fatal */ }
}

// ── P3-63 §4.1 · the view captions — what each view ANSWERS, in one line ────
// The seven views are named, not explained (the §4 discoverability finding).
// ONE map, ONE stamping pass; the element is created once per container and its
// text updated in place, so re-renders never duplicate it. `data-view-caption`
// is the probe's read-back.
const VIEW_CAPTIONS = {
  cards: "Themes ranked by the selected window — hover a stock for its move, click it to open its plan.",
  // Fix 2026-09-26: the "map" DOM host is SHARED — STATE.view === "cards" builds
  // the card tree into it, STATE.view === "map" (Pro) or the Beginner s2 step
  // (ui/js/heatmap.js) mounts the treemap into the SAME container — so it needs
  // its own caption, chosen in applyViewCaptions() below, never the cards one.
  map: "Answers: where the market moved today — every stock as a tile, sized by turnover, coloured by return.",
  breadth: "Answers: are more stocks rising or falling? See market breadth, participation, and daily change.",
  matrix: "Answers: which themes and sectors are strongest across the windows, right now.",
  bubbles: "Answers: where each sector's money moved today — one dot per stock, by its return.",
  rrg: "Relative Rotation Graph (RRG): compare sector strength with its recent movement over time.",
  radar: "Answers: which setups are ready, almost ready, or not tradeable tonight — and why.",
  track: "Answers: how this tool's own past calls have actually resolved.",
};
const VIEW_CAPTION_HOSTS = { cards: "map", breadth: "breadthwrap", matrix: "matrixwrap", themes: "themeswrap", bubbles: "bubblewrap", rrg: "rrgwrap", radar: "radarwrap", track: "trackwrap" };
function applyViewCaptions() {
  if (typeof document === "undefined" || !document.getElementById) return 0;
  let n = 0;
  // The "map" host renders either the card tree (STATE.view === "cards") or the
  // treemap/heatmap (STATE.view === "map", or the Beginner s2 map step) — same
  // container, two different answers, so the caption for that ONE host is
  // chosen by which is actually mounted, never hardcoded to "cards".
  const heroMapActive = (STATE.view === "map") || beginnerMapStepActive();
  Object.keys(VIEW_CAPTION_HOSTS).forEach((key) => {
    const host = document.getElementById(VIEW_CAPTION_HOSTS[key]);
    if (!host) return;
    let el = null;
    for (let i = 0; i < host.children.length; i++) {
      const c = host.children[i];
      if (c && c.classList && c.classList.contains("view-caption")) { el = c; break; }
    }
    if (!el) {
      el = document.createElement("div");
      el.className = "view-caption";
      el.setAttribute("data-view-caption", key);
      if (host.firstChild) host.insertBefore(el, host.firstChild);
      else host.appendChild(el);
    }
    const capKey = (key === "cards" && heroMapActive) ? "map" : key;
    el.setAttribute("data-view-caption", capKey);
    el.textContent = VIEW_CAPTIONS[capKey];
    n += 1;
  });
  return n;
}
// Desk V2 §3 (items 8/9, owner-gate audit 2026-09-27): TODAY is active whenever
// the Explore router either does not exist yet or reports "today" as the current
// screen — the same test app.js already used at the TODAY-mount call site further
// down in render(). Pulled out so render() and renderPulseStrip() share ONE
// definition instead of two copies that could drift.
function todayScreenActive() {
  try {
    const E = window.SATMAPS_EXPLORE;
    return !(E && typeof E.currentScreen === "function" && E.currentScreen() !== "today");
  } catch (e) { return true; }
}
// Binds the lower DIRECTION tape only to published, session-scoped regime fields.
// This is display validation, not a second breadth calculation.
function directionReadoutModel(payload) {
  const date = payload && typeof payload.session === "string" ? payload.session : "";
  const parsedDate = /^\d{4}-\d{2}-\d{2}$/.test(date) ? new Date(date + "T00:00:00Z") : null;
  const session = parsedDate && !Number.isNaN(parsedDate.getTime()) && parsedDate.toISOString().slice(0, 10) === date ? date : null;
  const regime = payload && payload.regime && typeof payload.regime === "object" ? payload.regime : {};
  const count = (value) => Number.isSafeInteger(value) && value >= 0 ? value : null;
  const net = (value) => Number.isSafeInteger(value) ? value : null;
  const medianReturn = typeof regime.medianReturn === "number" && Number.isFinite(regime.medianReturn)
    ? regime.medianReturn : null;
  return {
    session,
    medianReturn,
    advances: count(regime.advCount),
    declines: count(regime.decCount),
    net: net(regime.netBreadth),
    scope: "Instrument counts, including ETFs"
  };
}
function renderDirectionReadout() {
  const model = directionReadoutModel(typeof DATA !== "undefined" ? DATA : null);
  const put = (id, text) => {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
  };
  const number = (value, signed) => value === null ? "Not available" :
    (signed && value > 0 ? "+" : "") + value.toLocaleString("en-IN");
  put("tape-direction-session", model.session || "Not available");
  put("tape-direction-median", model.medianReturn === null ? "Not available" :
    (model.medianReturn > 0 ? "+" : "") + model.medianReturn.toFixed(2) + "%");
  put("tape-direction-net", number(model.net, true));
  put("tape-direction-advdec", number(model.advances, false) + " / " + number(model.declines, false));
  put("tape-direction-scope", model.scope + (model.session ? " · " + model.session : " · session not reported"));
}
function shouldRefreshLegacyBeginnerZone() {
  return STATE.mode === "beginner" && STATE.beginnerStep === "s1" &&
    !todayScreenActive() && (STATE.view === "cards" || STATE.view === "classic");
}
function beginnerMapStepActive() {
  // The legacy map step remains a route only while the card view is selected;
  // The legacy map step must not override an explicitly selected Explore view.
  return STATE.beginnerStep === "s2" && (STATE.view === "cards" || STATE.view === "classic");
}
function render() {
  const root = document.getElementById("map");
  const matrixWrap = document.getElementById("matrixwrap");
  const themesWrap = document.getElementById("themeswrap");
  const bubbleWrap = document.getElementById("bubblewrap");
  const rrgWrap = document.getElementById("rrgwrap");
  const radarWrap = document.getElementById("radarwrap");
  const trackWrap = document.getElementById("trackwrap");
  const breadthWrap = document.getElementById("breadthwrap");   // V1 Phase 6 (§6.2)
  const ribbon = document.getElementById("themeribbon");
  // I1: the pulse strip is on EVERY screen and every render path. Re-rendering it
  // here (6 buttons) keeps the one item that depends on a live setting — the A10
  // portfolio heat — honest after a capital/risk change, and costs nothing else.
  try { renderPulseStrip(); } catch (_) { /* the strip is never fatal */ }
  try { renderDirectionReadout(); } catch (_) { /* source readout must not block screen rendering */ }

  // Legacy Beginner S2 may stand in for the map while the Cards view is selected.
  // Route selection belongs to STATE.view, not copy presentation.
  const beginnerMapStep = beginnerMapStepActive();
  const showMatrix = !beginnerMapStep && STATE.view === "matrix";
  /* DEC-113 / S-14c: Themes is its own host now, so it needs its own visibility
   * line. Before the split both routes shared #matrixwrap and this one flag. */
  const showThemes = !beginnerMapStep && STATE.view === "themes";
  const showScatter = !beginnerMapStep && STATE.view === "bubbles";
  const showRrg = !beginnerMapStep && STATE.view === "rrg";
  const showRadar = !beginnerMapStep && STATE.view === "radar";
  const showTrack = !beginnerMapStep && STATE.view === "track";
  const showBreadth = !beginnerMapStep && STATE.view === "breadth";   // V1 Phase 6 (§6.2)
  if (matrixWrap) matrixWrap.style.display = showMatrix ? "block" : "none";
  if (themesWrap) themesWrap.style.display = showThemes ? "block" : "none";
  if (bubbleWrap) bubbleWrap.style.display = showScatter ? "block" : "none";
  if (rrgWrap) rrgWrap.style.display = showRrg ? "block" : "none";
  if (radarWrap) radarWrap.style.display = showRadar ? "block" : "none";
  if (trackWrap) trackWrap.style.display = showTrack ? "block" : "none";
  if (breadthWrap) breadthWrap.style.display = showBreadth ? "block" : "none";
  if (ribbon) ribbon.style.display = (showRrg || showRadar || showMatrix || showTrack || showBreadth) ? "none" : "flex";
  if (root) root.style.display = (showScatter || showRrg || showRadar || showMatrix || showTrack || showBreadth) ? "none" : "block";

  const status = document.getElementById("modestatus");
  if (status) {
    // item 8 (owner-gate audit 2026-09-27): TODAY carries no legacy status line
    // ("classic cards · today · top: today · strips: 5 days | 1 month" under the
    // title) — checked first so it wins regardless of what STATE.view still holds
    // underneath the TODAY screen.
    if (todayScreenActive()) {
      const sess = (typeof DATA !== "undefined" && DATA && DATA.session) ? DATA.session : "";
      status.textContent = "window: " + periodLabel() + (sess ? " · " + sess : "");
    }
    else if (showMatrix) status.textContent = `matrix · ${STATE.matrixGrain} grain`;
    else if (showRrg) status.textContent = "RRG · sector rotation";
    else if (showScatter) status.textContent = `flow · ${periodLabel()}`;
    else if (showRadar) status.textContent = "tactical radar · EOD setups";
    else if (showTrack) status.textContent = "track record · full past-call history";
    else if (showBreadth) status.textContent = `breadth · ${(DATA.breadth && DATA.breadth.dates ? DATA.breadth.dates.length : 0)} sessions`;
    else if (STATE.view === "map" || beginnerMapStep) status.textContent = `map · ${periodLabel()}`;
    else if (STATE.view === "classic") status.textContent = `classic cards · ${periodLabel()} · top: today · strips: 5 days | 1 month`;
    else status.textContent = `cards · ${periodLabel()} · top: today · strips: 5 days | 1 month`;
  }

  // ── the strata legend for the card views (hero spec §3.2) ──────────────────
  // Measured 2026-09-26 (screenshot): the week/month strips render as real colour
  // bands but with no key they are decorative, not readable — the vision pass could
  // see the bands and could not say what they mean. The words are the SAME as the
  // map's legend ("top: today · strips: 5 days | 1 month") so the two views cannot
  // teach the reader two different things.
  //
  // The cards view has NO wrapper of its own (measured: no #cards-wrap / #cardsview
  // / #cardswrap exists — the chips are appended straight into each industry card's
  // `.chips` div, app.js:5309). So the legend is parented to the FIRST `.chips`
  // element's parent, which is the industry card, and the element is created once
  // and updated in place (idempotent across re-renders).
  // (the strata legend is painted further down, after renderTickers — see there)

  updateFilterStatus();
  // ═══ STEP 3 (Desk V2 handoff 2026-09-26): TODAY is the landing screen ═══════
  // Desk V2 is one screen. TODAY is rendered on the default interface and every
  // other surface is hidden while Tonight is active.
  // Step 5 replaces this temporary Explore menu with the real one; until then the
  // menu exists so no view becomes unreachable, exactly as the handoff requires.
  const todayHost = document.getElementById("today");
  if (todayHost && typeof window.renderToday === "function") {
    // An Explore screen may be showing. app.js's render() runs on every view change,
    // and if it hid every legacy host unconditionally it would UNDO the router's
    // choice immediately (measured 2026-09-26: all four Explore hosts had
    // hostVisible=false, height 0 and only ['today'] visible, while their content
    // was fully present in the DOM - breadth 144 KB, setups 5.0 MB). So the
    // hiding is skipped whenever a non-TODAY screen is active.
    const exploreActive = !todayScreenActive();
    if (!exploreActive) {
      try {
        window.renderToday(todayHost);
        const cardsOnToday = STATE.view === "cards" || STATE.view === "classic";
        const legacy = ["screen-s1", "screen-s2", "screen-s3", "screen-s4",
          "breadthwrap", "matrixwrap", "themeswrap", "bubblewrap", "rrgwrap", "radarwrap", "trackwrap"];
        for (const id of legacy) {
          const elx = document.getElementById(id);
          if (elx && elx !== todayHost) elx.style.display = "none";
        }
        if (root) root.style.display = cardsOnToday ? "block" : "none";
      } catch (e) { /* TODAY must never blank the app; the legacy views stay */ }
    }
  }
  renderTickers();
  // The strata legend is painted HERE, not above: on the card paths the `.chips`
  // containers are created by the card render, which runs AFTER this point in
  // render(). Measured 2026-09-26: with the call before it, `document.querySelector
  // (".chips")` returned null on the first paint, the function returned early, and
  // the legend never appeared — twice — while every suite stayed green.
  paintStrataLegend();
  // ── P3-63 §4.1 · the one-line caption under every view's title ─────────────
  // Discoverability: each view states what it ANSWERS, in one line, above its
  // content (idempotent — the element is created once per container and reused).
  applyViewCaptions();
  if (showMatrix) { renderMatrix(); applyViewCaptions(); return; }
  /* DEC-113 / S-14c (2026-10-10). Themes has its own host (#themeswrap), its own
     table (#themestable) and its own tbody (#themes-tbody), and renderMatrix() fills
     that tbody when document.documentElement.dataset.screen === "themes". This line
     was missing: showThemes was computed and used only for visibility, so navigating to
     Themes mounted an EMPTY table. Measured 2026-10-10 on
     views/staging/s14c_accept_20261010_orch37.html — themesTbodyRows = 0 while the
     Matrix route rendered 58, with 0 page errors, so every suite stayed green over a
     blank screen. renderMatrix() branches internally on the published route; this
     branch only decides that Themes reaches it at all. */
  if (showThemes) { renderMatrix(); applyViewCaptions(); return; }
  if (showRrg) { drawRrg(); applyViewCaptions(); return; }
  if (showScatter) { renderBreadthFlowView(); applyViewCaptions(); return; }
  if (showRadar) { renderRadar(); applyViewCaptions(); return; }
  if (showTrack) { renderTrackRecord(); applyViewCaptions(); return; }
  if (showBreadth) { renderBreadthCommandView(); applyViewCaptions(); return; }

  // Legacy Map step (s2) uses the same heatmap renderer as the Explore Map.
  // Handle it before the container is cleared: the renderer keeps its instance,
  // so a new window recolours the same rows instead of rebuilding the treemap.
  const heroMap = (STATE.view === "map") || beginnerMapStepActive();
  if (heroMap && typeof renderHeatmap === "function") {
    let strata = true;
    try { strata = localStorage.getItem("satmaps_strata") !== "0"; } catch (_) { strata = true; }
    renderHeatmap(root, filteredRows(), { window: STATE.period, sizeBy: "adtv", words: STATE.mode === "beginner", strata: strata, shade: mapShadeOn() ? "halftone" : "flat" });
    try { applyExplain(root); } catch (_) { /* copy is never fatal */ }
    applyViewCaptions();   // P3-63: the heatmap mount clears #map — restamp the caption
    if (status) status.textContent = "sector map · " + (window.SatMapsHeatmap ? SatMapsHeatmap.resolveWindow(STATE.period).label : periodLabel());
    return;
  }

  root.innerHTML = "";   // the card tree below owns the container from here
  applyViewCaptions();   // P3-63: the caption is the FIRST child of #map on the cards view

  // Build tree
  const tree = new Map();
  for (const r of filteredRows()) {
    const sec = r.sector || "(no sector)";
    if (!tree.has(sec)) tree.set(sec, new Map());
    const groups = tree.get(sec);
    if (!groups.has(r.grp)) groups.set(r.grp, new Map());
    const inds = groups.get(r.grp);
    if (!inds.has(r.ind)) inds.set(r.ind, new Map());
    const subs = inds.get(r.ind);
    if (!subs.has(r.sub)) subs.set(r.sub, []);
    subs.get(r.sub).push(r);
  }

  const isUnclassifiedSector = (name) => {
    if (!name) return true;
    const s = name.trim().toLowerCase();
    return s.startsWith("(") || s.includes("unmapped") || s.includes("lookup failed") || s.includes("no sector");
  };

  // Dynamic Sorting Helper
  const getThemeSortMetric = (t) => {
    if (!t) return -9999;
    if (STATE.themeSort === "rs") return (t.groupRs !== undefined ? t.groupRs : 0) * 0.6 + (t.medianRel63d !== undefined ? t.medianRel63d : 0) * 0.4;
    if (STATE.themeSort === "rvol") return Math.min(t.themeRvol || t.medianRvol || 0, 10.0);
    if (STATE.themeSort === "breadth") return t.breadth !== undefined ? t.breadth : 0;
    if (STATE.themeSort === "alpha") return 0;
    // Default "auto": Relative Strength (RS20 & RS63) is primary, with breadth and volume surge as boosters
    const rs20 = t.groupRs !== undefined ? t.groupRs : 0;
    const rs63 = t.medianRel63d !== undefined ? t.medianRel63d : 0;
    const br = t.breadth !== undefined ? (t.breadth - 50.0) * 0.05 : 0;
    const rv = Math.min(Math.max((t.themeRvol || 1.0) - 1.0, -0.5), 1.5) * 0.5;
    return rs20 * 2.0 + rs63 * 1.0 + br + rv;
  };

  const getSecMeta = (name) => (DATA.sectorThemes || []).find((s) => s.name === name);
  const getIndMeta = (name) => (DATA.industryThemes || []).find((i) => i.name === name);

  // Sub-Industry Sort Function
  const subSorter = (a, b) => {
    if (STATE.themeSort === "alpha") return (STATE.themeSortAsc ? 1 : -1) * a.name.localeCompare(b.name);
    const tA = DATA.themes.find((t) => t.name === a.name);
    const tB = DATA.themes.find((t) => t.name === b.name);
    return (STATE.themeSortAsc ? -1 : 1) * (getThemeSortMetric(tB) - getThemeSortMetric(tA));
  };

  const indSorter = (a, b) => {
    if (STATE.themeSort === "alpha") return (STATE.themeSortAsc ? 1 : -1) * a.name.localeCompare(b.name);
    const metaA = getIndMeta(a.name);
    const metaB = getIndMeta(b.name);
    const scoreA = metaA ? getThemeSortMetric(metaA) : sum(a.subs, (s) => s.weight);
    const scoreB = metaB ? getThemeSortMetric(metaB) : sum(b.subs, (s) => s.weight);
    return (STATE.themeSortAsc ? -1 : 1) * (scoreB - scoreA);
  };

  const secSorter = (a, b) => {
    const aUnclass = isUnclassifiedSector(a.name);
    const bUnclass = isUnclassifiedSector(b.name);
    if (aUnclass && !bUnclass) return 1;
    if (!aUnclass && bUnclass) return -1;
    if (STATE.themeSort === "alpha") return (STATE.themeSortAsc ? 1 : -1) * a.name.localeCompare(b.name);
    const metaA = getSecMeta(a.name);
    const metaB = getSecMeta(b.name);
    const scoreA = metaA ? getThemeSortMetric(metaA) : -9999;
    const scoreB = metaB ? getThemeSortMetric(metaB) : -9999;
    return (STATE.themeSortAsc ? -1 : 1) * (scoreB - scoreA);
  };

  const sectors = [...tree.entries()].map(([name, groups]) => ({
    name,
    groups: [...groups.entries()].map(([gname, inds]) => ({
      name: gname,
      inds: [...inds.entries()].map(([iname, subs]) => ({
        name: iname,
        subs: [...subs.entries()].map(([sname, rows]) => ({
          name: sname, rows, weight: sum(rows, (r) => r.t),
        })).sort(subSorter),
      })).sort(indSorter),
    })).sort((a, b) => sum(b.inds, (i) => sum(i.subs, (s) => s.weight)) - sum(a.inds, (i) => sum(i.subs, (s) => s.weight))),
  })).sort(secSorter);

  const etfIndex = sectors.findIndex((s) => s.name === "Exchange Traded Funds");
  if (etfIndex >= 0) {
    const etfSec = sectors.splice(etfIndex, 1)[0];
    if (STATE.showEtf) sectors.push(etfSec);
  }

  // BUGFIX 2026-09-19 (owner ask): when drilled into an industry/sector from
  // the matrix, give an obvious way back to the whole map.
  if ((STATE.industry || STATE.sector) && root) {
    const focusedName = STATE.industry || STATE.sector;
    const bar = document.createElement("div");
    bar.className = "focus-clear-bar";
    const msg = document.createElement("span");
    msg.innerHTML = `Showing only <b>${htmlEscape(focusedName)}</b> — the rest of the map is hidden.`;
    bar.appendChild(msg);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "focus-clear-btn";
    btn.textContent = "✕ Clear — show entire map";
    btn.title = "Remove the industry/sector focus and rebuild the full sector map";
    btn.addEventListener("click", () => {
      STATE.industry = "";
      STATE.sector = "";
      if (window.location.hash && window.location.hash.startsWith("#theme=")) {
        history.replaceState(null, "", window.location.pathname + window.location.search);
      }
      populateFilters();
      renderWithFlip();
      updateFilterStatus();
    });
    bar.appendChild(btn);
    root.appendChild(bar);
  }

  // Populate Sector Leadership Ribbon with top sectors
  const secPillsEl = document.getElementById("sec-pills");
  if (secPillsEl) {
    secPillsEl.innerHTML = "";
    const topSectors = sectors.filter(s => s.name !== "Exchange Traded Funds" && !isUnclassifiedSector(s.name)).slice(0, 8);
    topSectors.forEach((s, idx) => {
      const sMeta = getSecMeta(s.name);
      const rsVal = sMeta && (sMeta.groupRs !== undefined ? sMeta.groupRs : sMeta.medianRel63d);
      const rsStr = rsVal !== undefined && rsVal !== null ? `${rsVal >= 0 ? "+" : ""}${rsVal.toFixed(1)}pp` : "";
      const pill = document.createElement("button");
      pill.type = "button";
      pill.className = "sec-pill";
      pill.innerHTML = `<span class="rk">#${idx + 1}</span> <b>${s.name}</b> ${rsStr ? `<span class="pp ${rsVal >= 0 ? "up" : "down"}">${rsStr}</span>` : ""}`;
      pill.title = `Scroll to ${s.name}`;
      pill.addEventListener("click", () => {
        const secAnchor = document.getElementById(`sector-${encodeURIComponent(s.name)}`);
        if (secAnchor) secAnchor.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      secPillsEl.appendChild(pill);
    });
  }

  for (let sIdx = 0; sIdx < sectors.length; sIdx++) {
    const sec = sectors[sIdx];
    const secEl = document.createElement("section");
    secEl.className = "sector";
    secEl.id = `sector-${encodeURIComponent(sec.name)}`;
    const secCount = sum(sec.groups, (g) => sum(g.inds, (i) => sum(i.subs, (s) => s.rows.length)));
    const secMeta = getSecMeta(sec.name);
    const secRs = secMeta && (secMeta.groupRs !== undefined ? secMeta.groupRs : secMeta.medianRel63d);
    const secBreadth = secMeta && secMeta.breadth !== undefined ? Math.round(secMeta.breadth) : null;
    const secTurnover = secMeta ? secMeta.turnoverCr : sum(sec.groups, (g) => sum(g.inds, (i) => sum(i.subs, (s) => s.weight)));

    // Collect all symbols in sector for TradingView Watchlist export
    const secSyms = [];
    for (const g of sec.groups) {
      for (const i of g.inds) {
        for (const s of i.subs) {
          for (const r of s.rows) secSyms.push("NSE:" + r.s);
        }
      }
    }

    const rankPill = `<span class="sec-rank-pill"${explainMark("sec-rank-pill")}>#${sIdx + 1}</span>`;
    let rsPill = "";
    const rel = relForPeriod(secMeta);
    if (rel) {
      rsPill = `<span class="hudpill ${rel.v >= 0 ? "up" : ""}"${explainMark("hudpill-rs")} style="font-size:var(--fs-micro); margin-left:4px;">${rel.v >= 0 ? "+" : ""}${rel.v.toFixed(1)} vs market<sup class="wtag">${rel.w}d</sup></span>`;
    } else if (secRs !== null && secRs !== undefined) {
      rsPill = `<span class="hudpill ${secRs >= 0 ? "up" : ""}"${explainMark("hudpill-rs")} style="font-size:var(--fs-micro); margin-left:4px;">${secRs >= 0 ? "+" : ""}${secRs.toFixed(1)} vs market<sup class="wtag">20d</sup></span>`;
    }
    const brPill = secBreadth !== null ? `<span class="hudpill"${explainMark("hudpill-breadth")} style="font-size:var(--fs-micro); margin-left:4px;">b ${secBreadth}%</span>` : "";
    const toPill = secTurnover ? `<span class="hudpill"${explainMark("hudpill-turnover")} style="font-size:var(--fs-micro); margin-left:4px;">₹${Math.round(secTurnover)}Cr</span>` : "";
    const tvBtn = `<button type="button" class="sec-copy-tv" title="Copy TradingView Watchlist for ${sec.name} (${secSyms.length} symbols)">${icon("clipboard", 12)} TV (${secSyms.length})</button>`;

    secEl.innerHTML = `<div class="sectorhead">${rankPill}<b>${sec.name}</b>${rsPill}${brPill}${toPill}<span class="muted" style="margin-left:6px; font-size:var(--fs-micro);">${secCount} names</span>${tvBtn}</div>`;

    const tvBtnEl = secEl.querySelector(".sec-copy-tv");
    if (tvBtnEl) {
      tvBtnEl.addEventListener("click", (e) => {
        e.stopPropagation();
        copyTradingViewList(sec.name, secSyms);
      });
    }

    for (const grp of sec.groups) {
      const gEl = document.createElement("div");
      gEl.className = "group";
      const gc = sum(grp.inds, (i) => sum(i.subs, (s) => s.rows.length));
      gEl.innerHTML = `<div class="grouphead">${grp.name} — ${gc}</div>`;

      /* S-14c (owner: replicate the previews / fix empty blocks): ONE grid per
         GROUP, not one per industry. The `div.industry` wrappers are invisible
         (they carry no header of their own) but each restarted its own 3-column
         grid at column 1, so a 1-2 theme industry left the row half-empty — the
         blank band the owner flagged above the theme list. Card ORDER is
         unchanged (industry iteration order is untouched); only the packing is. */
      const cards = document.createElement("div");
      cards.className = "cards";

      for (const ind of grp.inds) {

        for (const sub of ind.subs) {
          const cap = CHIPS_PER_ROW * MAX_ROWS;
          const rows = [...sub.rows].sort(compareCardChipRows);
          const shown = rows.slice(0, cap);
          const vals = rows.map((r) => valueOf(r, STATE.period)).filter((v) => v !== null && v !== undefined);
          const ordered = [...vals].sort((a, b) => a - b);
          const median = ordered.length ? ordered[Math.floor(ordered.length / 2)] : null;
          const adv = vals.filter((v) => v > 0).length;
          const breadthPct = vals.length ? Math.round(100 * adv / vals.length) : 0;
          const moodWord = breadthPct >= 65 ? "strong" : (breadthPct <= 35 ? "fading" : "mixed");

          const themeMeta = DATA.themes.find((t) => t.name === sub.name);
          const rvolMeasured = sub.rows.some((r) => r && r.rvol20 !== null && r.rvol20 !== undefined && Number.isFinite(Number(r.rvol20)));
          const rsMeasured = sub.rows.some((r) => r && r.rs20 !== null && r.rs20 !== undefined && Number.isFinite(Number(r.rs20)));
          const rvolValue = rvolMeasured && themeMeta && themeMeta.themeRvol !== null && themeMeta.themeRvol !== undefined && Number.isFinite(Number(themeMeta.themeRvol)) ? Number(themeMeta.themeRvol) : null;
          const groupRsValue = rsMeasured && themeMeta && themeMeta.groupRs !== null && themeMeta.groupRs !== undefined && Number.isFinite(Number(themeMeta.groupRs)) ? Number(themeMeta.groupRs) : null;
          const reactorMeasured = !!(themeMeta && sub.rows.some((r) => r && r.reactor !== null && r.reactor !== undefined && Number.isFinite(Number(r.reactor))));
          const reactorValue = reactorMeasured && themeMeta.reactor !== null && themeMeta.reactor !== undefined && Number.isFinite(Number(themeMeta.reactor)) ? Number(themeMeta.reactor) : null;
          const isHot = themeMeta && themeMeta.state === "LEADING";
          const rank = DATA.themeRanks[sub.name];
          /* Owner 2026-10-06: the old right column led with `b 0% breadth`, which
             counted only members surviving the active filters — so the number
             silently changed meaning as chips were applied, and turnover described
             group SIZE rather than direction. Replaced with the shape of the move
             (1d/5d/20d relative return), what is actually forming inside the group,
             and relative strength with activity. Same three lines, no extra height,
             every value a real published field. Turnover moved into the tooltip
             because it is context, not direction. */
          const _tf = (v) => (v !== null && v !== undefined && Number.isFinite(Number(v))) ? Number(v) : null;
          const _rel1 = _tf(themeMeta && themeMeta.medianRel1d);
          const _rel5 = _tf(themeMeta && themeMeta.medianRel5d);
          const _rel20 = _tf(themeMeta && themeMeta.medianRel20d);
          const _fmtRel = (v) => v === null ? "—" : (v >= 0 ? "+" : "") + v.toFixed(1) + "%";
          /* medianRel20d and groupRs are the SAME number in the builder
             (`"medianRel20d": round(grp_rs, 2)`), so printing both would show the
             same figure twice. The 20-day number is carried by the RS line; the
             shape line therefore shows 1d / 5d only, and says so. */
          const themeShapeText = themeMeta ? `${_fmtRel(_rel1)} · ${_fmtRel(_rel5)}` : "—";
          const themeShapeTitle = themeMeta
            ? `Median return of this group's members relative to the whole market. 1 day: ${_rel1 === null ? "unavailable" : _rel1.toFixed(2) + "%"}; 5 days: ${_rel5 === null ? "unavailable" : _rel5.toFixed(2) + "%"}; 20 days: ${_rel20 === null ? "unavailable" : _rel20.toFixed(2) + "%"}. This is the shape of the move, not a forecast.`
            : "Group metadata is unavailable for this card.";
          const _setupCount = _tf(themeMeta && themeMeta.setupCount);
          const themeFormingText = themeMeta ? `${_setupCount === null ? "—" : Math.round(_setupCount)} · ${vals.length ? breadthPct + "%" : "—"}` : "—";
          /* Do NOT phrase this as "N of M members": verified in the live payload,
             10 of 185 groups publish a setupCount LARGER than their member count
             (e.g. Construction Vehicles setups=7 / members=4), so the two fields
             count different populations and any ratio between them would be a
             false claim. They are reported side by side, never divided. */
          const themeFormingTitle = themeMeta
            ? `${_setupCount === null ? "No setup count published for this group." : Math.round(_setupCount) + " named setups recorded for this group today."} ${vals.length ? breadthPct + "% of the members still visible after your filters are rising - narrowing the filters narrows this share, so it is not a fixed property of the group." : "No members remain after the active filters, so no share can be computed."} The setup count and the member count come from different populations and are not a ratio.`
            : "Group metadata is unavailable for this card.";

          const card = document.createElement("div");
          card.className = "card" + (isHot ? " hot-theme" : "");
          card.id = `card-${encodeURIComponent(sub.name)}`;
          card.dataset.themeName = String(sub.name);

          const head = document.createElement("div");
          head.className = "cardhead";
          /* Card structure to the owner's reference (brutal_B_light.png, 2026-09-28).
             The reference card is: a FLAG bar carrying rank + name only; then a body with
             the hero numeral on the left and the mood stamp + meta column stacked on the
             right; then the breadth bar; then the chip grid.
             Previously every one of those was a sibling inside a single `.row1` flexbox,
             which is why the header measured 97/126/127/147/167px across one sector and the
             mood stamp sat in the flag. The wrappers below are ADDITIVE and change no field:
             every stamp, pill, value and the click path stay exactly as they were. */
          /* Card hero redesign (owner 2026-09-28, spec §6.2 add-on §5.5): no separate
             full-width reactor row and no standalone legend banner. Reactor folds into
             the SAME cardmeta stack as breadth/turnover/RS (one plain mono line each,
             nothing new computed); the legend explanation ("top: today · strips: 5 days
             | 1 month · a green tile with red strips …") moves into a small `?` icon on
             the flag itself — see .cardhead-help below — instead of its own banner row
             (paintStrataLegend() is now a no-op for exactly this reason, see its def). */
          head.innerHTML = `
            <div class="row1">
              ${rank ? `<span class="rankbadge${rank === 1 ? " is-lead" : ""}">#${rank}</span>` : ""}
              <b title="${sub.name}">${sub.name}</b>
              <button type="button" class="cardhead-help" aria-label="legend" title="top tile: today; strips: 5 days | 1 month; dashed border: Swing Z neutral/coiled or oversold">?</button>
              <span class="cardhead-mood ${moodWord}">${moodWord}</span>
            </div>
            <div class="cardbody">
              <span class="hudpill ${median === null ? "" : (median >= 0 ? "up" : "down")}"${explainMark("hudpill-median")}>${median !== null ? (median >= 0 ? "+" : "") + median.toFixed(1) + "%" : "—"}</span>
              <div class="cardmeta">
                ${themeMeta ? `
                <span class="card-meta-line" data-metric="shape" title="${themeShapeTitle}">
                  <b>${themeShapeText}</b> <span>the line below shows the 1-day, 5-day and 20-day change</span>
                </span>
                <span class="card-meta-line" data-metric="forming" title="${themeFormingTitle}">
                  <b>${themeFormingText}</b> <span>set-ups found · members up (filters applied)</span>
                </span>
                <span class="card-meta-line" data-metric="rs" title="All-theme median 20-session relative strength versus the market, in percentage points. Turnover: ${Number.isFinite(Number(themeMeta.turnoverCr)) ? "₹" + Number(themeMeta.turnoverCr).toFixed(1) + " Cr across the whole theme" : "unavailable"}.">
                  <b>${groupRsValue === null ? "—" : `relative strength ${groupRsValue >= 0 ? "+" : ""}${groupRsValue.toFixed(1)}`}</b> <span>vs market, reactor activity ${reactorValue === null ? "—" : reactorValue.toFixed(1) + "×"}</span>
                </span>` : `
                <span class="card-meta-line" data-metric="breadth" title="Share of members rising, counted only among members that survive the active filters. Change the filters and this share changes with them.">
                  <b>${vals.length ? `${breadthPct}%` : "—"}</b> <span>members up (filters applied)</span>
                </span>`}
                ${(() => {
                /* Group-burst stamp (owner request 2026-09-27). Counts only — see
                   compute_group_burst() in build_theme_matrix.py for why the medians
                   hid this. NOT VALIDATED: the engine basis is still flagged NOT SAFE
                   in design/ENGINE_CORE_AUDIT_2026-09-27.md, so this carries an
                   explicit "not validated" title and never claims an edge. Purely
                   additive: it reads themeMeta.burstN / burstNMembers, both of which
                   the payload already carries, and changes no existing stamp. */
                if (!themeMeta || themeMeta.burstN === null || themeMeta.burstN === undefined) return "";
                const of = themeMeta.burstNMembers || 0;
                const isB = themeMeta.burstState === "BURST";
                if (!isB && themeMeta.burstN < 3) return "";
                const thrustTxt = (themeMeta.thrustN === null || themeMeta.thrustN === undefined) ? "—" : String(themeMeta.thrustN);
                const why = `${themeMeta.burstN} of ${of} names above 3x volume` +
                  (themeMeta.thrustN ? `, ${themeMeta.thrustN} thrust` : "") +
                  (themeMeta.flowUpFrac ? `, ${Math.round(themeMeta.flowUpFrac * 100)}% up 5%+` : "") +
                  " — NOT VALIDATED, display only, moves no ranking";
                return `<span class="cardhead-burst${isB ? " is-burst" : ""}" title="${why}">` +
                  `burst ${themeMeta.burstN}/${of} · thrust ${htmlEscape(thrustTxt)}</span>`;
              })()}
              </div>
            </div>
            <div class="card-breadth" title="${breadthPct}% of members up on the selected window">
              <i class="up" style="width:${Math.max(0, Math.min(100, breadthPct))}%"></i>
              <i class="down" style="width:${Math.max(0, 100 - Math.min(100, breadthPct))}%"></i>
            </div>`;
          card.appendChild(head);

          const chips = document.createElement("div");
          chips.className = "chips";
          for (const r of shown) chips.appendChild(chip(r, sub.name, ind.name));
          /* theme-drawer flag click */
          (function (cardEl, themeName) {
            const flag = cardEl.querySelector(".cardhead .row1");
            if (!flag) return;
            flag.setAttribute("role", "button");
            flag.setAttribute("tabindex", "0");
            flag.title = (flag.title || themeName) + " — open theme analytics";
            const open = (ev) => {
              if (ev.target && ev.target.closest && ev.target.closest(".cardhead-help")) return;
              ev.preventDefault();
              ev.stopPropagation();
              if (typeof openThemeDrawer === "function") openThemeDrawer(themeName);
            };
            flag.addEventListener("click", open);
            flag.addEventListener("keydown", (ev) => {
              if (ev.key === "Enter" || ev.key === " ") open(ev);
            });
            cardEl.setAttribute("tabindex", "0");
            cardEl.addEventListener("keydown", (ev) => {
              if (ev.target !== cardEl) return;
              if (ev.key === "Enter") open(ev);
            });
          })(card, sub.name);
          card.appendChild(chips);

          if (rows.length > cap) {
            const more = document.createElement("div");
            more.className = "more";
            more.textContent = `+${rows.length - cap} more`; more.title = "Largest by turnover shown";
            card.appendChild(more);
          }
          cards.appendChild(card);
        }
      }
      gEl.appendChild(cards);
      secEl.appendChild(gEl);
    }
    root.appendChild(secEl);
  }
  // A.1 (hover micro-copy): the theme matrix rows carry the setup badge and the
  // sector rank pills; the ribbon's chips are stamped one by one in chip(), so
  // the ribbon is not walked again here.
  try { applyExplain(document.getElementById("matrix-tbody")); } catch (_) {}
}

// FLIP Layout Animation Engine
function renderWithFlip() {
  const container = document.getElementById("map");
  if (!container || STATE.view !== "cards" || !container.children.length) {
    render();
    return;
  }
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    render();
    return;
  }
  const oldCards = Array.from(container.querySelectorAll(".card"));
  oldCards.forEach((c) => {
    if (typeof c.getAnimations === "function") c.getAnimations().forEach((a) => a.cancel());
  });
  const firstRects = new Map();
  oldCards.forEach((c) => {
    if (c.id) firstRects.set(c.id, c.getBoundingClientRect());
  });

  render();

  const newCards = Array.from(container.querySelectorAll(".card"));
  newCards.forEach((card) => {
    const first = firstRects.get(card.id);
    if (!first) return;
    const last = card.getBoundingClientRect();
    const dx = first.left - last.left;
    const dy = first.top - last.top;
    if (dx !== 0 || dy !== 0) {
      card.animate([
        { transform: `translate(${dx}px, ${dy}px)` },
        { transform: "none" }
      ], {
        duration: 380,
        easing: "cubic-bezier(0.2, 0, 0, 1)"
      });
    }
  });
}

// Ticker Ribbon Particle Canvas
function initRibbonFlow() {
  const canvas = document.getElementById("flowcanvas");
  if (!canvas || !canvas.parentElement) return;
  const ctx = canvas.getContext("2d");
  const dprF = window.devicePixelRatio || 1; // W15-B1: crisp on HiDPI
  let w = canvas.width = canvas.parentElement.clientWidth * dprF;
  let h = canvas.height = canvas.parentElement.clientHeight * dprF;
  canvas.style.width = canvas.parentElement.clientWidth + "px";
  canvas.style.height = canvas.parentElement.clientHeight + "px";
  ctx.setTransform(dprF, 0, 0, dprF, 0, 0);
  window.addEventListener("resize", () => {
    if (!canvas.parentElement) return;
    w = canvas.width = canvas.parentElement.clientWidth * dprF;
    h = canvas.height = canvas.parentElement.clientHeight * dprF;
    canvas.style.width = canvas.parentElement.clientWidth + "px";
    canvas.style.height = canvas.parentElement.clientHeight + "px";
    ctx.setTransform(dprF, 0, 0, dprF, 0, 0);
  });

  const particles = Array.from({ length: 45 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    vx: 0.5 + Math.random() * 1.5,
    size: 1 + Math.random() * 2,
    alpha: 0.15 + Math.random() * 0.35
  }));

  function loop() {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#38bdf8";
    particles.forEach((p) => {
      p.x += p.vx;
      if (p.x > w) p.x = 0;
      ctx.globalAlpha = p.alpha;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fill();
    });
    requestAnimationFrame(loop);
  }
  loop();
}

// Live Flow Replay Simulation
let replayInterval = null;

/* BUG G28 2026-09-18 — session replay scrubber (replaces period-cycling Flow Replay) */
let replayTimer = null;
let liveReplayDisplay = null;
function replayLen() {
  return (DATA.replay && DATA.replay.dates && DATA.replay.dates.length) ? DATA.replay.dates.length : 0;
}
function setReplaySessionLabel(date, historical) {
  const label = document.getElementById("replay-date-label");
  if (label) label.textContent = historical
    ? `${date} returns · build ${DATA.session} · other panels remain live`
    : `${DATA.session} (live)`;
  updateWindowLabel();
}
function restoreLiveReplayDisplay() {
  if (!liveReplayDisplay) return;
  const { regimeText, regimeClass, slopeText, breadthText, volText } = liveReplayDisplay;
  const badge = document.querySelector(".tape-badge-regime");
  const slope = document.querySelector(".tape-badge-slope");
  const card = document.querySelector(".tape-badge-card");
  const b50 = document.getElementById("tape-breadth50");
  const vol = document.getElementById("tape-volratio");
  if (badge) badge.textContent = regimeText;
  if (slope) slope.textContent = slopeText;
  if (card) card.className = regimeClass;
  if (b50) b50.textContent = breadthText;
  if (vol) vol.textContent = volText;
}
function restoreLiveReplay(opts) {
  const n = replayLen();
  const dates = DATA?.replay?.dates || [];
  const liveIdx = dates.indexOf(DATA.session);
  STATE.replayActive = false;
  STATE.replayIdx = liveIdx >= 0 ? liveIdx : n;
  if (DATA.rows) for (const r of DATA.rows) {
    if (!r || r._liveC === undefined) continue;
    r.c = r._liveC;
    delete r._liveC;
  }
  restoreLiveReplayDisplay();
  const scrub = document.getElementById("replay-scrub");
  if (scrub && n) { scrub.max = String(n - 1); scrub.value = String(liveIdx >= 0 ? liveIdx : n - 1); }
  setReplaySessionLabel(DATA.session, false);
  if (!(opts && opts.silent)) {
    if (typeof renderWithFlip === "function") renderWithFlip();
    else if (typeof render === "function") render();
  }
}
function applyReplayIndex(idx, opts) {
  const n = replayLen();
  if (!n) return;
  idx = Math.max(0, Math.min(n - 1, idx | 0));
  STATE.replayIdx = idx;
  const date = DATA.replay.dates[idx];
  const live = DATA.session;
  STATE.replayActive = date !== live;
  if (STATE.replayActive && STATE.period !== 1) {
    STATE.period = 1;
    document.querySelectorAll(".modes button[data-period]").forEach((b) => {
      b.classList.toggle("on", Number(b.dataset.period) === 1);
    });
  }
  setReplaySessionLabel(date, STATE.replayActive);
  const scrub = document.getElementById("replay-scrub");
  if (scrub) { scrub.max = String(n - 1); scrub.value = String(idx); }
  const h1 = document.querySelector("header h1");
  if (h1 && date) {
    h1.textContent = h1.textContent.replace(/·\s*\d{4}-\d{2}-\d{2}/, "· " + date);
    if (!/·\s*\d{4}-\d{2}-\d{2}/.test(h1.textContent) && date) {
      /* leave title if pattern missing */
    }
  }
  // Regime strip
  const rg = (DATA.replay.regimes && DATA.replay.regimes[idx]) || null;
  if (rg) {
    const badge = document.querySelector(".tape-badge-regime");
    const slope = document.querySelector(".tape-badge-slope");
    const card = document.querySelector(".tape-badge-card");
    if (badge) badge.textContent = rg.regime || "—";
    if (slope) slope.textContent = (rg.substate || "").toString().toLowerCase().replace(/_/g, " ");
    if (card) {
      card.className = "tape-badge-card regime-" + String(rg.regime || "").toUpperCase();
    }
    const b50 = document.getElementById("tape-breadth50");
    if (b50) b50.textContent = (rg.breadth_above50 != null ? Number(rg.breadth_above50).toFixed(1) : "—") + "%";
    const vol = document.getElementById("tape-volratio");
    if (vol) vol.textContent = (rg.vol_ratio != null ? Number(rg.vol_ratio).toFixed(2) : "—") + "x";
  } else if (STATE.replayActive) {
    restoreLiveReplayDisplay();
    const label = document.getElementById("replay-date-label");
    if (label) label.textContent += " · regime live";
  }
  // Override day change on rows for chip colour when scrubbing
  if (DATA.rows) {
    for (const r of DATA.rows) {
      if (!r || !r.s) continue;
      const series = DATA.replay?.c1?.[r.s];
      if (STATE.replayActive) {
        if (r._liveC === undefined) r._liveC = r.c;
        const v = series ? series[idx] : null;
        r.c = (v == null ? null : v);
      } else if (r._liveC !== undefined) {
        r.c = r._liveC;
        delete r._liveC;
      }
    }
  }
  if (!(opts && opts.silent)) {
    if (typeof renderWithFlip === "function") renderWithFlip();
    else if (typeof render === "function") render();
  }
}
function stopReplayPlay() {
  if (replayTimer) { clearInterval(replayTimer); replayTimer = null; }
  STATE.isReplaying = false;
  const btn = document.getElementById("btn-replay-play");
  if (btn) btn.textContent = "Play";
}
function toggleReplayPlay() {
  const n = replayLen();
  if (!n) return;
  if (STATE.isReplaying) { stopReplayPlay(); return; }
  if (!STATE.replayActive) applyReplayIndex(0);
  STATE.isReplaying = true;
  const btn = document.getElementById("btn-replay-play");
  if (btn) btn.textContent = "Stop";
  replayTimer = setInterval(() => {
    let next = (STATE.replayIdx == null ? 0 : STATE.replayIdx) + 1;
    if (next >= n) {
      stopReplayPlay();
      if (DATA.replay.dates[n - 1] === DATA.session) restoreLiveReplay();
      else applyReplayIndex(n - 1);
      return;
    }
    applyReplayIndex(next);
  }, 900);
}
function wireSessionScrubber() {
  const n = replayLen();
  const scrub = document.getElementById("replay-scrub");
  const prev = document.getElementById("btn-replay-prev");
  const next = document.getElementById("btn-replay-next");
  const play = document.getElementById("btn-replay-play");
  const live = document.getElementById("btn-replay-live");
  if (!scrub) return;
  if (!n) {
    scrub.disabled = true;
    const label = document.getElementById("replay-date-label");
    if (label) label.textContent = "no history/";
    return;
  }
  scrub.min = "0";
  scrub.max = String(n - 1);
  const liveIdx = DATA.replay.dates.indexOf(DATA.session);
  liveReplayDisplay = {
    regimeText: document.querySelector(".tape-badge-regime")?.textContent || "",
    regimeClass: document.querySelector(".tape-badge-card")?.className || "tape-badge-card",
    slopeText: document.querySelector(".tape-badge-slope")?.textContent || "",
    breadthText: document.getElementById("tape-breadth50")?.textContent || "",
    volText: document.getElementById("tape-volratio")?.textContent || ""
  };
  if (liveIdx >= 0) applyReplayIndex(liveIdx, { silent: true });
  else restoreLiveReplay({ silent: true });
  scrub.addEventListener("input", () => { stopReplayPlay(); applyReplayIndex(Number(scrub.value)); });
  if (prev) prev.addEventListener("click", () => {
    stopReplayPlay();
    const idx = STATE.replayActive ? STATE.replayIdx - 1 : (liveIdx >= 0 ? liveIdx - 1 : n - 1);
    if (idx >= 0) applyReplayIndex(idx);
  });
  if (next) next.addEventListener("click", () => {
    stopReplayPlay();
    if (STATE.replayActive && STATE.replayIdx + 1 < n) applyReplayIndex(STATE.replayIdx + 1);
  });
  if (play) play.addEventListener("click", toggleReplayPlay);
  if (live) live.addEventListener("click", () => {
    stopReplayPlay();
    restoreLiveReplay();
  });
}

function toggleFlowReplay() {
  /* G28: legacy period-cycle replay retired — use session scrubber */
  const play = document.getElementById("btn-replay-play");
  if (play) play.click();
}

// BUGFIX 2026-09-19: the period-button click binder was lost in the
// declutter/calm passes (present in the 203154 backup, absent afterwards) —
// the window row rendered but every click did nothing. Restored verbatim.
document.querySelectorAll(".modes button[data-period]").forEach((btn) => {
  btn.addEventListener("click", () => {
    STATE.period = Number(btn.dataset.period);
    document.querySelectorAll(".modes button[data-period]").forEach((b) => b.classList.toggle("on", b === btn));
    updateWindowLabel();
    renderWithFlip();
  });
});

// S-14c: a stored DEFAULT WINDOW (set in Settings → Display & Risk) re-applies at
// boot through the SAME button path, so the label, the .on state and the render
// can never disagree with STATE.period.
(function () {
  try {
    const stored = getStoredNum("satmaps_period", 1);
    if (stored !== 1) {
      const b = document.querySelector('.modes button[data-period="' + stored + '"]');
      if (b) setTimeout(() => { try { b.click(); } catch (e) {} }, 0);
    }
  } catch (e) {}
})();

// BUGFIX 2026-09-19 (owner ask): LEADING theme pills in the ribbon open the
// industry overview below — scroll to its card and flash-highlight it. If the
// card is hidden behind an active drill-down filter, clear the filter first.
function wireThemePills() {
  document.querySelectorAll(".themepill[data-target]").forEach((pillEl) => {
    if (pillEl.dataset.pillWired) return;
    pillEl.dataset.pillWired = "1";
    pillEl.addEventListener("click", () => {
      const targetId = pillEl.getAttribute("data-target") || "";
      const name = targetId.replace(/^card-/, "");
      // builder writes data-target with the raw name; card ids are
      // encodeURIComponent'd — try both before giving up
      const findBy = (n) => document.querySelector(`[id="card-${CSS.escape(n)}"]`)
        || document.querySelector(`[id="card-${CSS.escape(encodeURIComponent(n))}"]`);
      let cardEl = findBy(name);
      if (!cardEl && (STATE.industry || STATE.sector)) {
        STATE.industry = "";
        STATE.sector = "";
        populateFilters();
        renderWithFlip();
        updateFilterStatus();
        cardEl = findBy(name);
      }
      if (!cardEl) return;
      cardEl.scrollIntoView({ behavior: "smooth", block: "start" });
      cardEl.classList.add("flash-theme");
      setTimeout(() => cardEl.classList.remove("flash-theme"), 1600);
    });
  });
}

function updateWindowLabel() {
  const el = document.getElementById("window-label");
  if (el) {
    const dates = DATA.sessionDates || [];
    const n = Math.min(STATE.period, dates.length);
    const to = dates[dates.length - 1];
    const from = dates[dates.length - n];
    const windowText = !to ? "" : (STATE.period === 1
      ? `window: today · ${to} (returns & breadth follow this window)`
      : `window: ${n} sessions · ${from} → ${to} (returns & breadth follow this window)`);
    const historicalDate = STATE.replayActive ? DATA.replay?.dates?.[STATE.replayIdx] : null;
    el.textContent = historicalDate
      ? `${windowText} · effective returns ${historicalDate}; build ${DATA.session}`
      : windowText;
  }
  const fn = document.getElementById("frozen-note");
  if (fn) fn.hidden = STATE.period === 1;
}

// W15-A4: the median-relative value nearest the selected window, with its
// actual window named — the strip stops pretending to follow the buttons.
function relForPeriod(meta) {
  if (!meta) return null;
  const pairs = [[1, meta.medianRel1d], [5, meta.medianRel5d], [20, meta.medianRel20d], [63, meta.medianRel63d]];
  let best = null, bd = Infinity;
  for (const [w, v] of pairs) {
    if (v === undefined || v === null || !isFinite(v)) continue;
    const d = Math.abs(w - STATE.period);
    if (d < bd) { bd = d; best = { w, v }; }
  }
  return best;
}

document.getElementById("inset").addEventListener("change", (e) => { STATE.inset = e.target.checked; render(); });
document.getElementById("showetf").addEventListener("change", (e) => { STATE.showEtf = e.target.checked; populateFilters(); renderWithFlip(); updateFilterStatus(); });
document.getElementById("sort-theme").addEventListener("change", (e) => { STATE.themeSort = e.target.value; renderWithFlip(); });
document.getElementById("color-mode").addEventListener("change", (e) => { STATE.colorMode = e.target.value; render(); });
document.getElementById("filter-universe").addEventListener("change", (e) => { STATE.universe = e.target.value; renderWithFlip(); updateFilterStatus(); });
document.getElementById("btn-flow-replay").addEventListener("click", toggleFlowReplay);
try { wireStoryPngExport(); } catch (e) {}
try { wireSessionScrubber(); } catch (e) {}

// W15-E8 remainder: one aria-live region announces state changes for SR users
const __liveRegion = document.getElementById("live-status");
function announceLive(msg) {
  if (__liveRegion) { __liveRegion.textContent = msg; }
}
const classicBtn = document.getElementById("btn-classic-cards");
function showClassicCards() {
  STATE.view = "classic";
  try { localStorage.setItem("satmaps_view", "classic"); } catch (e) {}
  document.querySelectorAll(".viewmodes button[data-view]").forEach((b) => b.classList.toggle("on", b.dataset.view === "classic"));
  render();
}
if (classicBtn) classicBtn.addEventListener("click", showClassicCards);
const strataBox = document.getElementById("cb-strata");
if (strataBox) {
  try { strataBox.checked = localStorage.getItem("satmaps_strata") !== "0"; } catch (e) {}
  strataBox.addEventListener("change", () => {
    try { localStorage.setItem("satmaps_strata", strataBox.checked ? "1" : "0"); } catch (e) {}
    render();
  });
}
// S-14f (E11): the Map halftone shading option — the same read/render pattern
// as strata. The flag rides renderHeatmap; the instance rebuilds so every
// painted leaf carries the dot-screen, and the probe reads the paint cost off
// window.__satmapsShadeStats.
const mapShadeBox = document.getElementById("cb-map-halftone");
if (mapShadeBox) {
  try { mapShadeBox.checked = mapShadeOn(); } catch (e) {}
  mapShadeBox.addEventListener("change", () => {
    try { localStorage.setItem("satmaps_map_shade", mapShadeBox.checked ? "1" : "0"); } catch (e) {}
    render();
  });
}
// V0 fix-up (2026-09-27): the legacy view tabs used to call render() directly,
// which left TODAY on screen (Desk V2 routes views only via the Explore menu —
// window.SATMAPS_EXPLORE.go(screen)). Map each data-view to its Explore screen
// key (SCREENS[key].view === data-view); "matrix" is ambiguous (both "themes"
// and "matrix" screens use view:"matrix") so it's pinned to the "matrix" key,
// which matches the tab's own label.
const DATA_VIEW_TO_EXPLORE_SCREEN = {
  breadth: "breadth",
  matrix: "matrix",
  themes: "themes",
  map: "market",
  bubbles: "flow",
  rrg: "rrg",
  radar: "setups",
  track: "record",
};
document.querySelectorAll(".viewmodes button[data-view]").forEach((btn) => {
  btn.addEventListener("click", () => {
    announceLive(`view switched to ${btn.textContent.trim()}`);
    STATE.view = btn.dataset.view;
    // P1-14 item 2 (addendum §4.1): remember the last view. The next load opens
    // on it; a first-ever load opens on `flow` (the STATE default above).
    try { localStorage.setItem("satmaps_view", STATE.view); } catch (e) {}
    // P1-16: entering the Setups screen re-arms its ONE-PASS entry choreography
    // (it plays once per entry, never on a re-render, never looping).
    if (STATE.view === "radar") vRadarEntryArmed = true;
    document.querySelectorAll(".viewmodes button[data-view]").forEach((b) => b.classList.toggle("on", b === btn));
    const screenKey = DATA_VIEW_TO_EXPLORE_SCREEN[btn.dataset.view];
    if (screenKey && window.SATMAPS_EXPLORE && typeof window.SATMAPS_EXPLORE.go === "function") {
      window.SATMAPS_EXPLORE.go(screenKey);
    } else {
      if (!screenKey) console.error(`legacy view tab data-view="${btn.dataset.view}" has no Explore screen mapping`);
      render();
    }
  });
});

document.getElementById("filter-sector").addEventListener("change", (e) => {
  STATE.sector = e.target.value; STATE.industry = ""; populateFilters(); renderWithFlip(); updateFilterStatus();
});
document.getElementById("filter-industry").addEventListener("change", (e) => {
  STATE.industry = e.target.value; renderWithFlip(); updateFilterStatus();
});

// Global Filter Bar: Search & Shortcuts
const searchInput = document.getElementById("fb-search");
const searchClear = document.getElementById("fb-clear");
if (searchInput) {
  searchInput.addEventListener("input", (e) => {
    STATE.search = e.target.value.trim();
    if (searchClear) searchClear.style.display = STATE.search ? "block" : "none";
    if (STATE.view === "matrix" || STATE.view === "themes") renderMatrix();
    else renderWithFlip();
    updateFilterStatus();
  });
  searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && STATE.search) {
      const q = STATE.search.toUpperCase();
      const exactMatch = allActiveRows().find((r) => r.s.toUpperCase() === q);
      if (exactMatch) {
        openDrawer(exactMatch.s);
      }
    }
  });
}
if (searchClear) {
  searchClear.addEventListener("click", () => {
    if (searchInput) searchInput.value = "";
    STATE.search = "";
    searchClear.style.display = "none";
    if (STATE.view === "matrix" || STATE.view === "themes") renderMatrix();
    else renderWithFlip();
    updateFilterStatus();
  });
}

window.addEventListener("keydown", (e) => {
  if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;

  // Slash search
  if (e.key === "/") {
    e.preventDefault();
    if (searchInput) {
      searchInput.focus();
      searchInput.select();
    }
    return;
  }

  // Drawer shortcuts when open
  const drawerEl = document.getElementById("drawer");
  const isDrawerOpen = drawerEl && drawerEl.classList.contains("open");
  if (isDrawerOpen) {
    if (e.key === "[" || e.key === "ArrowLeft") {
      e.preventDefault();
      const btnPrev = document.getElementById("btn-prev-sym");
      if (btnPrev) btnPrev.click();
      return;
    }
    if (e.key === "]" || e.key === "ArrowRight") {
      e.preventDefault();
      const btnNext = document.getElementById("btn-next-sym");
      if (btnNext) btnNext.click();
      return;
    }
    if (e.key === "c" || e.key === "C") {
      e.preventDefault();
      const btnCopy = document.getElementById("btn-copy-levels");
      if (btnCopy) btnCopy.click();
      return;
    }
    return;
  }

  // Shortlist Radar View Navigation (j/k, Up/Down, Enter)
  if (STATE.view === "radar") {
    const cards = Array.from(document.querySelectorAll("#radarwrap .cand-row"));
    if (!cards.length) return;

    if (e.key === "j" || e.key === "ArrowDown") {
      e.preventDefault();
      STATE.focusedRadarIndex = (STATE.focusedRadarIndex + 1) % cards.length;
      cards.forEach((c, idx) => c.classList.toggle("focused", idx === STATE.focusedRadarIndex));
      cards[STATE.focusedRadarIndex].scrollIntoView({ block: "nearest", behavior: "smooth" });
    } else if (e.key === "k" || e.key === "ArrowUp") {
      e.preventDefault();
      STATE.focusedRadarIndex = (STATE.focusedRadarIndex - 1 + cards.length) % cards.length;
      cards.forEach((c, idx) => c.classList.toggle("focused", idx === STATE.focusedRadarIndex));
      cards[STATE.focusedRadarIndex].scrollIntoView({ block: "nearest", behavior: "smooth" });
    } else if (e.key === "Enter") {
      if (STATE.focusedRadarIndex >= 0 && STATE.focusedRadarIndex < cards.length) {
        e.preventDefault();
        const sym = cards[STATE.focusedRadarIndex].getAttribute("data-sym");
        if (sym) openDrawer(sym);
      }
    }
  }
});

// Shortlist toolbar inputs
const inpMinPriceR = document.getElementById("inp-min-price");
if (inpMinPriceR) {
  inpMinPriceR.addEventListener("change", (e) => {
    STATE.minPrice = Number(e.target.value) || 0;
    renderRadar();
  });
}
const cbRrgMult = document.getElementById("cb-rrg-multiples");
if (cbRrgMult) {
  cbRrgMult.addEventListener("change", () => {
    const wrap = document.getElementById("rrg-multiples");
    if (wrap) wrap.hidden = !cbRrgMult.checked;
    if (cbRrgMult.checked) drawRrgMultiples();
  });
}
const btnRrgPlay = document.getElementById("btn-rrg-play");
if (btnRrgPlay) btnRrgPlay.addEventListener("click", playRrgTail);
const rrgTableBody = document.querySelector("#rrgtable tbody");
if (rrgTableBody) {
  rrgTableBody.addEventListener("click", (event) => {
    const button = event.target && event.target.closest ? event.target.closest("button[data-rrg-sector]") : null;
    if (!button || !rrgTableBody.contains(button)) return;
    const name = button.getAttribute("data-rrg-sector");
    if (!selectRrgSector(name)) return;
    const focused = Array.from(rrgTableBody.querySelectorAll("button[data-rrg-sector]"))
      .find((candidate) => candidate.getAttribute("data-rrg-sector") === name);
    if (focused) focused.focus();
  });
}
const inpCapital = document.getElementById("inp-capital");
if (inpCapital) {
  inpCapital.addEventListener("change", (e) => {
    commitSizingInput("capital", e.target.value);
  });
}
const inpRiskPct = document.getElementById("inp-risk-pct");
if (inpRiskPct) {
  inpRiskPct.addEventListener("change", (e) => {
    commitSizingInput("riskPct", e.target.value);
  });
}
const inpMaxExp = document.getElementById("inp-max-exp");
if (inpMaxExp) {
  inpMaxExp.addEventListener("change", (e) => {
    commitSizingInput("maxExpPct", e.target.value);
  });
}

// Phase 2b (guide §2.2 / master §2.5): risk profile — persisted, owner-chosen.
// The per-trade risk ceiling follows the profile (standard 2%, aggressive up to
// 3%), and so does the max-open-risk ceiling (8% / 12%). Every plan surface reads
// it through computeLevels, so one switch re-grades the whole board.
function setRiskProfile(profile) {
  const table = window.RISK_PROFILES || {};
  const name = table[profile] ? profile : "standard";
  const prof = table[name] || { riskPctMax: 2, maxOpenRisk: 8 };
  STATE.riskProfile = name;
  STATE.maxOpenRisk = prof.maxOpenRisk;
  if (isFinite(STATE.riskPct) && STATE.riskPct > prof.riskPctMax) {
    STATE.riskPct = prof.riskPctMax;   // standard tops out at 2%, aggressive at 3%
    try { localStorage.setItem("satmaps_user_risk_pct", STATE.riskPct); } catch (e) {}
  }
  try { localStorage.setItem("satmaps_risk_profile", name); } catch (e) {}
  try { render(); } catch (e) {}
  return { profile: name, riskPct: STATE.riskPct, maxOpenRisk: STATE.maxOpenRisk };
}
window.setRiskProfile = setRiskProfile;
window.getRiskProfile = () => ({
  profile: STATE.riskProfile,
  riskPct: STATE.riskPct,
  maxOpenRisk: STATE.maxOpenRisk,
  entryShift: (window.RISK_PROFILES && window.RISK_PROFILES[STATE.riskProfile] ? window.RISK_PROFILES[STATE.riskProfile].entryShift : 0),
  stopShift: (window.RISK_PROFILES && window.RISK_PROFILES[STATE.riskProfile] ? window.RISK_PROFILES[STATE.riskProfile].stopShift : 0),
});

const minAdtvInput = document.getElementById("filter-min-adtv");
if (minAdtvInput) {
  minAdtvInput.addEventListener("input", (e) => {
    STATE.minAdtv = parseFloat(e.target.value) || 0;
    renderWithFlip();
    updateFilterStatus();
  });
}

document.querySelectorAll('input[name="liqmode"]').forEach((r) => {
  r.addEventListener("change", (e) => {
    // A2 (2026-09-23): 'dim' no longer exists as a state — an old radio value is
    // read as 'hide' so nothing can grey a name out again.
    STATE.liqMode = (e.target.value === "dim") ? "hide" : e.target.value;
    renderWithFlip();
    updateFilterStatus();
  });
});

const btnReset = document.getElementById("fb-reset");
if (btnReset) {
  btnReset.addEventListener("click", () => {
    STATE.search = "";
    STATE.universe = "all";
    STATE.minAdtv = 2.0;
    STATE.liqMode = "hide";
    STATE.sector = "";
    STATE.industry = "";
    STATE.showEtf = false;
    if (searchInput) { searchInput.value = ""; if (searchClear) searchClear.style.display = "none"; }
    const uSel = document.getElementById("filter-universe"); if (uSel) uSel.value = "all";
    if (minAdtvInput) minAdtvInput.value = "2";
    const dimRadio = document.querySelector('input[name="liqmode"][value="dim"]');
    if (dimRadio) dimRadio.checked = true;
    const etfCb = document.getElementById("showetf"); if (etfCb) etfCb.checked = false;
    populateFilters();
    if (STATE.view === "matrix" || STATE.view === "themes") renderMatrix();
    else renderWithFlip();
    updateFilterStatus();
  });
}

// Matrix Toolbar: Grain buttons
document.querySelectorAll(".grain-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    STATE.matrixGrain = btn.dataset.grain;
    document.querySelectorAll(".grain-btn").forEach((b) => b.classList.toggle("on", b === btn));
    renderMatrix();
  });
});

// Matrix Toolbar: Sort select
const sortFieldSel = document.getElementById("matrix-sort-field");
if (sortFieldSel) {
  sortFieldSel.addEventListener("change", (e) => {
    STATE.matrixSort = e.target.value;
    STATE.matrixSortAsc = defaultMatrixSortAsc(STATE.matrixSort);
    renderMatrix();
  });
}

const matrixDirection = document.getElementById("matrix-direction");
if (matrixDirection) matrixDirection.addEventListener("change", () => { STATE.matrixSortAsc=matrixDirection.value==="asc";renderMatrix(); });
const matrixQuery=document.getElementById("matrix-query");
if(matrixQuery)matrixQuery.addEventListener("input",()=>{STATE.matrixQuery=matrixQuery.value;renderMatrix();});
const matrixReset=document.getElementById("matrix-reset");
if(matrixReset)matrixReset.addEventListener("click",()=>{STATE.matrixQuery="";STATE.sector="";STATE.search="";matrixQuery.value="";STATE.matrixSort="rankRs63";STATE.matrixSortAsc=true;renderMatrix();});

// Matrix Toolbar: Table header clicks
/* DEC-113 / S-14c (2026-10-10). The selector was #matrixtable th[data-sort], so the
   Themes table's own data-sort headers (#themestable) were never wired: the attribute
   was advertised in the markup and did nothing. Both tables drive the same
   STATE.matrixSort / STATE.matrixSortAsc, so one binding covers both and the Themes
   headers sort for real. #themestable is queried alongside, not instead — the Matrix
   table must keep its existing behaviour unchanged. */
document.querySelectorAll("#matrixtable th[data-sort], #themestable th[data-sort]").forEach((th) => {
  th.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); th.click(); } });
  th.addEventListener("click", () => {
    const field = th.dataset.sort;
    if (STATE.matrixSort === field) {
      STATE.matrixSortAsc = !STATE.matrixSortAsc;
    } else {
      STATE.matrixSort = field;
      STATE.matrixSortAsc = defaultMatrixSortAsc(field);
    }
    renderMatrix();
  });
});

// Density Mode Handlers
const btnCompact = document.getElementById("btn-density-compact");
const btnComfy = document.getElementById("btn-density-comfy");
const btnLarge = document.getElementById("btn-density-large");

function setDensity(mode) {
  document.body.classList.remove("density-compact", "density-large");
  if (btnCompact) btnCompact.classList.toggle("on", mode === "sm");
  if (btnComfy) btnComfy.classList.toggle("on", mode === "md");
  if (btnLarge) btnLarge.classList.toggle("on", mode === "lg");
  if (mode === "sm") document.body.classList.add("density-compact");
  else if (mode === "lg") document.body.classList.add("density-large");
  try { localStorage.setItem("satmaps_density", mode); } catch(err) {}
  if (typeof updateChipWidth === "function") updateChipWidth(); // G26
}

if (btnCompact) btnCompact.addEventListener("click", () => setDensity("sm"));
if (btnComfy) btnComfy.addEventListener("click", () => setDensity("md"));
if (btnLarge) btnLarge.addEventListener("click", () => setDensity("lg"));

// Restore density
try {
  // W15-F6: default to Large so tickers never truncate; saved preference wins
  try { renderSurveillanceBanner(); try { renderSessionClockBanner(); setInterval(renderSessionClockBanner, 60000); } catch(e) {} } catch (e) {}
  setDensity(localStorage.getItem("satmaps_density") || "lg");
} catch(err) { setDensity("lg"); }

// Focus Mode Toggle

/* BUG declutter 2026-09-18 */
(function wireDeclutterUI() {
  try { document.body.classList.add("quiet-cards"); try { if (localStorage.getItem("satmaps_calm") !== "0") document.body.classList.add("calm"); else document.body.classList.remove("calm"); } catch(e) { document.body.classList.add("calm"); }; } catch (e) {}
  if (STATE.showBadges) {
    try { document.body.classList.add("show-badges"); } catch (e) {}
  }
  const btnMenu = document.getElementById("btn-view-menu");
  const pop = document.getElementById("view-popover");
  if (btnMenu && pop) {
    btnMenu.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const open = pop.hasAttribute("hidden");
      if (open) {
        pop.removeAttribute("hidden");
        btnMenu.setAttribute("aria-expanded", "true");
      } else {
        pop.setAttribute("hidden", "");
        btnMenu.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("click", (ev) => {
      if (!pop.hasAttribute("hidden") && !pop.contains(ev.target) && ev.target !== btnMenu && !btnMenu.contains(ev.target)) {
        pop.setAttribute("hidden", "");
        btnMenu.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && !pop.hasAttribute("hidden")) {
        pop.setAttribute("hidden", "");
        btnMenu.setAttribute("aria-expanded", "false");
      }
    });
  }
  const btnBadges = document.getElementById("btn-show-badges");
  if (btnBadges) {
    btnBadges.setAttribute("aria-pressed", STATE.showBadges ? "true" : "false");
    if (STATE.showBadges) btnBadges.classList.add("on");
    btnBadges.addEventListener("click", () => {
      STATE.showBadges = !STATE.showBadges;
      try { localStorage.setItem("satmaps_show_badges", STATE.showBadges ? "1" : "0"); } catch (e) {}
      btnBadges.setAttribute("aria-pressed", STATE.showBadges ? "true" : "false");
      btnBadges.classList.toggle("on", STATE.showBadges);
      document.body.classList.toggle("show-badges", STATE.showBadges);
      if (typeof render === "function") render();
      else if (typeof renderWithFlip === "function") renderWithFlip();
    });
  }
})();

/* BUG calm-pass toggle */
(function wireCalmToggle() {
  const btn = document.getElementById("btn-calm-mode");
  if (!btn) return;
  const apply = () => {
    const on = document.body.classList.contains("calm");
    btn.setAttribute("aria-pressed", on ? "true" : "false");
    btn.classList.toggle("on", on);
  };
  apply();
  btn.addEventListener("click", () => {
    document.body.classList.toggle("calm");
    try { localStorage.setItem("satmaps_calm", document.body.classList.contains("calm") ? "1" : "0"); } catch (e) {}
    apply();
  });
  try {
    const pref = localStorage.getItem("satmaps_calm");
    if (pref === "0") document.body.classList.remove("calm");
    if (pref === "1") document.body.classList.add("calm");
    apply();
  } catch (e) {}
})();

const btnFocus = document.getElementById("btn-focus-mode");
if (btnFocus) {
  btnFocus.addEventListener("click", () => {
    const isFocus = document.body.classList.toggle("focus-mode");
    btnFocus.classList.toggle("on", isFocus);
    try { localStorage.setItem("satmaps_focus_mode", isFocus ? "1" : "0"); } catch(err) {}
  });
  try {
    if (localStorage.getItem("satmaps_focus_mode") === "1") {
      document.body.classList.add("focus-mode");
      btnFocus.classList.add("on");
    }
  } catch(err) {}
}

// Global TradingView Watchlist & Notification Toast
window.showToast = function(msg) {
  let toast = document.getElementById("satmaps-toast");
  if (!toast) {
    toast = document.createElement("div");
    toast.id = "satmaps-toast";
    toast.style.cssText = "position:fixed; bottom:24px; right:24px; z-index:9999; background:#10b981; color:#fff; font-weight:700; font-size:12px; padding:8px 16px; border-radius:6px; box-shadow:0 6px 20px rgba(0,0,0,0.6); transition:opacity 0.25s ease; pointer-events:none; border:1px solid #34d399;";
    document.body.appendChild(toast);
  }
  toast.textContent = msg;
  toast.style.display = "block";
  toast.style.opacity = "1";
  setTimeout(() => {
    toast.style.opacity = "0";
    setTimeout(() => { toast.style.display = "none"; }, 260);
  }, 2400);
};

window.copyTradingViewList = function(title, symbols) {
  if (!symbols || !symbols.length) return;
  const txt = symbols.join(", ");
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(() => {
      showToast(`Copied ${symbols.length} ${title} symbols for TradingView!`);
    }).catch(() => {
      prompt(`Copy TradingView Watchlist for ${title}:`, txt);
    });
  } else {
    prompt(`Copy TradingView Watchlist for ${title}:`, txt);
  }
};

// Export CSV
const btnCsv = document.getElementById("btn-export-csv");
if (btnCsv) {
  btnCsv.addEventListener("click", exportMatrixCsv);
}

window.addEventListener("hashchange", () => {
  checkUrlHash();
  renderWithFlip();
});

checkUrlHash();

// Legacy step links remain available from their explicit detail screens.
document.querySelectorAll(".step-btn").forEach((btn) => {
  btn.addEventListener("click", () => setBeginnerStep(btn.dataset.step));
});

const bShowEl = document.getElementById("b-filter-show");
if (bShowEl) bShowEl.addEventListener("change", (e) => {
  STATE.bShowFilter = e.target.value;
  render();
});

const bSecEl = document.getElementById("b-filter-sector");
if (bSecEl) bSecEl.addEventListener("change", (e) => {
  STATE.bSectorFilter = e.target.value;
  render();
});

const bSortEl = document.getElementById("b-filter-sort");
if (bSortEl) bSortEl.addEventListener("change", (e) => {
  STATE.bSortFilter = e.target.value;
  render();
});

const bResetEl = document.getElementById("b-filter-reset");
if (bResetEl) bResetEl.addEventListener("click", () => {
  STATE.bShowFilter = "all";
  STATE.bSectorFilter = "";
  STATE.bSortFilter = "winners";
  if (bShowEl) bShowEl.value = "all";
  if (bSecEl) bSecEl.value = "";
  if (bSortEl) bSortEl.value = "winners";
  render();
});

populateBeginnerFilters();
populateFilters();
updateFilterStatus();
updateWindowLabel();

// U2: watchlist heat — combined risk of ticked names vs the risk profile's max
// open risk ceiling (Phase 2b: §2.5 profile cap, 8% standard / 12% aggressive;
// the old hard-coded 6% ceiling is superseded). Risk per name comes from the plan
// helper, so heat and the sizing panels cannot disagree.
function updateS4Heat() {
  const heatEl = document.getElementById("s4-heat");
  if (!heatEl) return;
  const rows = allActiveRows();
  const checked = [...document.querySelectorAll(".s4-check:checked")].map((c) => c.dataset.symbol);
  if (!checked.length) { heatEl.textContent = "Tick names to see combined risk (heat)."; heatEl.classList.remove("hot"); return; }
  let totalRisk = 0, withPlan = 0;
  for (const sym of checked) {
    const r = rows.find((x) => x.s === sym);
    if (!r) continue;
    const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
    if (lv && lv.shares > 0) { totalRisk += lv.riskRupees; withPlan++; }
  }
  // S-47 / DEC-069: the heat percentage divides by capital — with any sizing
  // setting invalid there is no percentage to state (this line used to print
  // "NaN% of ..."). Withhold it, named, exactly like the plan buckets do.
  const capital = (typeof STATE.capital === "number" && isFinite(STATE.capital) && STATE.capital > 0) ? STATE.capital : null;
  const riskOk = (typeof STATE.riskPct === "number" && isFinite(STATE.riskPct) && STATE.riskPct >= 0.1 && STATE.riskPct <= 10);
  const expOk = (typeof STATE.maxExpPct === "number" && isFinite(STATE.maxExpPct) && STATE.maxExpPct >= 5 && STATE.maxExpPct <= 100);
  const ceiling = Number(STATE.maxOpenRisk) || 8;
  if (capital === null || !riskOk || !expOk) {
    heatEl.textContent = "Combined risk withheld — a Settings input is invalid.";
    heatEl.classList.remove("hot");
    return;
  }
  const pct = (totalRisk / capital) * 100;
  heatEl.innerHTML = `If you take the ${withPlan} ticked name(s): <b>${formatRupees(totalRisk)}</b> at risk = <b>${pct.toFixed(1)}% of ${formatRupees(capital)}</b>` +
    (pct > ceiling ? ` — above the ${ceiling}% max open risk (${STATE.riskProfile || "standard"} profile)` : ` — within the ${ceiling}% max open risk (${STATE.riskProfile || "standard"} profile)`);
  heatEl.classList.toggle("hot", pct > ceiling);
}
document.addEventListener("change", (e) => {
  if (e.target && e.target.classList && e.target.classList.contains("s4-check")) updateS4Heat();
});

// P1-14 item 2 (addendum §4.1): the shell's own `class="on"` sits on the `cards`
// button; the stored view (localStorage satmaps_view, else `flow`) is the truth,
// so the switcher is synced to it before the first render.
function syncViewButtons() {
  let matched = null;
  document.querySelectorAll(".viewmodes button[data-view]").forEach((b) => {
    const on = b.dataset.view === STATE.view;
    b.classList.toggle("on", on);
    if (on) matched = b.dataset.view;
  });
  return matched;
}
// P1-14 item 3 (addendum §4.1): the chrome budget. The sector pills, the legend
// strip and the map filters stop occupying their own rows above the content —
// they move into the View popover, one click away. NOTHING is deleted: each block
// keeps its element, its id, its listeners and its own hidden logic, so every
// render path and every copy stamp keeps working. The 36px row above them is the
// pulse strip (I1). The tape is NOT touched (owner DEC-005: it stays until the
// owner swaps it after this gate).
function collapseChromeIntoViewPopover() {
  const pop = document.getElementById("view-popover");
  if (!pop) return [];
  const moved = [];
  const blocks = [
    ["sectorribbon", "Strongest sectors"],
    ["map-legend", "Map legend"],
    ["filterbar-details", "Map filters (liquidity, universe, sector)"],
  ];
  blocks.forEach((b) => {
    const el = document.getElementById(b[0]);
    if (!el || el.parentNode === pop) return;
    const wrap = document.createElement("div");
    wrap.className = "vp-moved";
    wrap.setAttribute("data-vp-moved", b[0]);
    const head = document.createElement("div");
    head.className = "vp-moved-head";
    head.textContent = b[1];
    wrap.appendChild(head);
    wrap.appendChild(el);
    pop.appendChild(wrap);
    moved.push(b[0]);
  });
  return moved;
}
// I1: the pulse strip is on EVERY screen — rendered and wired before the first
// view paints. Its values never animate (R4): the first frame already carries
// the final numbers, and render() refreshes them on every path.
try { renderPulseStrip(); } catch (e) { /* the strip is never fatal */ }
try { wirePulseStrip(); } catch (e) { /* the strip is never fatal */ }
try { syncViewButtons(); } catch (e) { /* the switcher sync is never fatal */ }
try { collapseChromeIntoViewPopover(); } catch (e) { /* the chrome collapse is never fatal */ }
try { initCrossHighlightBus(); } catch (e) { /* the bus is never fatal */ }
try { renderMastheadTicker(); } catch (e) { /* the ticker is never fatal */ }

// STEP 3 (Desk V2 handoff 2026-09-26): the boot path renders TODAY for BOTH
// modes. Before this, the beginner branch called setBeginnerStep(STATE.beginnerStep)
// and NEVER called render(), so the landing screen stayed empty (measured 2026-09-26:
// #today innerHTML.length === 0 across every sample after a clean load, while a
// manual render() painted all ten elements). Desk V2 is ONE screen, so the boot
// renders it directly and setBeginnerStep is left to the Explore/legacy paths.
try {
  if (typeof window.renderToday === "function") {
    const t = document.getElementById("today");
    if (t) {
      if (todayScreenActive()) { t.style.display = ""; window.renderToday(t); }
      else t.style.display = "none";
    }
  }
} catch (e) { /* TODAY must never blank the app */ }
function renderBootScreen() {
  const E = window.SATMAPS_EXPLORE;
  const screen = E && typeof E.currentScreen === "function" ? E.currentScreen() : "today";
  if (screen !== "today" && E && typeof E.go === "function") {
    E.go(screen);
    return "explore";
  }
  if (typeof render === "function") render();
  return "today";
}
initRibbonFlow();
wireThemePills();

// Canvas Scatter Hover Tooltip & Click Handler
const tip = document.getElementById("bubtip");
const canvasEl = document.getElementById("bubbles");
if (canvasEl && tip) {
  canvasEl.addEventListener("mousemove", (event) => {
    const rect = canvasEl.getBoundingClientRect();
    const mx = event.clientX - rect.left, my = event.clientY - rect.top;
    let best = null, bestD = 900;
    for (const b of BUBBLES) {
      const d = (b.x - mx) ** 2 + (b.y - my) ** 2;
      if (d < bestD) { bestD = d; best = b; }
    }
    if (!best) { tip.style.display = "none"; return; }
    const r = best.row;
    tip.innerHTML = `<b>${r.s}</b> · ${r.c == null ? "return unavailable at selected replay session" : `${r.c >= 0 ? "+" : ""}${r.c.toFixed(2)}% at selected session`}` +
      `<br>3M RS Excess: <b>${r.rs63 >= 0 ? "+" : ""}${r.rs63.toFixed(1)}pp</b> · Accel: <b>${r.accel5 >= 0 ? "+" : ""}${r.accel5.toFixed(1)}pp</b>` +
      `<br>Turnover: ₹${r.t.toFixed(1)}Cr · 20D ADTV: ₹${r.adtvCr.toFixed(1)}Cr` +
      (r.reactor ? `<br>Reactor Score: <b>${icon("bolt", 12)}${r.reactor}</b> (q=${r.qRatio}x, d=${r.dRatio}x)` : "") +
      (r.d !== null ? ` · Delivery: ${r.d.toFixed(1)}%` : "") +
      `<br><span style="color:#94a3b8;">${r.sector} › ${r.sub}</span><br><span style="color:#3b82f6;">(Click to open Dossier)</span>`;
    tip.style.display = "block";
    tip.style.left = Math.min(event.clientX + 14, window.innerWidth - 340) + "px";
    tip.style.top = (event.clientY + 14) + "px";
  });
  canvasEl.addEventListener("mouseleave", () => { tip.style.display = "none"; });
  canvasEl.addEventListener("click", () => {
    if (tip.style.display !== "none" && BUBBLES.length) {
      const rect = canvasEl.getBoundingClientRect();
      const mx = event.clientX - rect.left, my = event.clientY - rect.top;
      let best = null, bestD = 900;
      for (const b of BUBBLES) {
        const d = (b.x - mx) ** 2 + (b.y - my) ** 2;
        if (d < bestD) { bestD = d; best = b; }
      }
      if (best) openDrawer(best.row.s);
    }
  });
}
// Interactive Chart Workspace Engine (HTML5 Dialog & Canvas Glow-Up)
const CW_STATE = window.CW_STATE = {
  symbol: null,
  row: null,
  zoomBars: 40,
  panOffset: 0,
  layers: {
    ema: true,
    base: true,
    plan: true,
    vol: true,
    grid: true,
  },
  hoverIdx: null,
  hoverPrice: null,
  hoverY: null,
  dragTarget: null,
  dragStartX: 0,
  dragStartY: 0,
  dragStartPan: 0,
  customEntry: null,
  customStop: null,
  initialized: false,
  yPrice: null,
  priceFromY: null,
  plotBounds: null,
  candleCoords: [],
};

function toggleCwLayer(layer) {
  if (CW_STATE.layers[layer] !== undefined) {
    CW_STATE.layers[layer] = !CW_STATE.layers[layer];
    const btn = document.querySelector(`.cw-pill[data-layer="${layer}"]`);
    if (btn) btn.classList.toggle("active", CW_STATE.layers[layer]);
    drawWorkspaceChart();
  }
}

function openChartWorkspace(sym) {
  if (!sym) sym = STATE.selectedSymbol;
  const rows = allActiveRows();
  let r = rows.find((x) => x.s === sym);
  if (!r && rows.length) r = rows[0];
  if (!r) return;
  if (typeof sendDynamicSubscribe === "function") sendDynamicSubscribe(r.s);

  CW_STATE.symbol = r.s;
  CW_STATE.row = r;
  const curCandles = getStockCandles(r);
  CW_STATE.zoomBars = Math.min(40, curCandles.length || 40);
  CW_STATE.panOffset = 0;
  CW_STATE.hoverIdx = null;
  CW_STATE.hoverPrice = null;
  CW_STATE.hoverY = null;
  CW_STATE.dragTarget = null;
  // Phase 2b: the default custom entry/stop are the PLAN's own levels (the store box
  // is display-only now) — one source for every number the workspace shows.
  const lvOpen = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
  CW_STATE.customEntry = (lvOpen && lvOpen.pivot) || null;
  CW_STATE.customStop = (lvOpen && lvOpen.stop) || null;

  let cwHazardsHtml = "";
  if (r.hazards && r.hazards.length) {
    if (r.hazards.includes("T2T")) cwHazardsHtml += '<span class="badge-hazard badge-t2t"' + explainMark("badge-hazard-t2t") + '>T2T</span>';
    if (r.hazards.includes("CIRCUIT_2PCT")) cwHazardsHtml += '<span class="badge-hazard badge-circuit"' + explainMark("badge-hazard-circuit") + '>2% BAND</span>';
    if (r.hazards.includes("LOW_LIQUIDITY") || r.hazards.includes("ILLIQUID")) cwHazardsHtml += '<span class="badge-hazard badge-illiquid"' + explainMark("badge-hazard-illiquid") + '>ILLIQ</span>';
  }
  document.getElementById("cw-sym").innerHTML = `${r.s}${r.ss ? ` <span class="ss-star"${explainMark("ss")} title="Strong Start (ss flag) — gapped up and held the low">${icon("star", 12)}</span>` : ""} ${cwHazardsHtml}`;
  document.getElementById("cw-px").textContent = r.px ? `₹${r.px.toFixed(2)}` : "—";
  const chgEl = document.getElementById("cw-chg");
    chgEl.textContent = r.c == null ? "—" : `${r.c >= 0 ? "+" : ""}${r.c.toFixed(2)}%`;
  const listedTag = r.listed ? ` · Listed ${r.listed}` : "";
  const gateRes = evaluateStockGates(r);
  let gateBadge = "";
  if (gateRes.enabled && !gateRes.passed) {
    gateBadge = ` · <span${explainMark("gate-badge")} style="color:#ef4444; font-weight:700;">${icon("warning", 12)} DISARMED (${gateRes.reason})</span>`;
  } else if (gateRes.enabled && gateRes.passed) {
    gateBadge = ` · <span${explainMark("gate-badge")} style="color:#10b981; font-weight:600;">${icon("shield", 12)} PASS (${gateRes.tier})</span>`;
  }
  document.getElementById("cw-sub").innerHTML = `${r.sub || r.ind || "—"} · <span${explainMark("rs63")}>3-month strength ${r.rs63 ? r.rs63.toFixed(1) + 'pp' : '—'}</span>${listedTag}${gateBadge}`;

  const catEl = document.getElementById("cw-cat");
  const catDetails = document.getElementById("cw-cat-details");
  if (r.epCatalyst) {
    let badgeClass = "cat-event";
    let badgeLabel = "RESULTS";
    if (r.epCatalyst.type === "DELAYED_RESULTS") {
      badgeClass = "cat-delayed";
      badgeLabel = `RESULTS +${r.epCatalyst.age}D DRIFT`;
    } else if (r.epCatalyst.type === "UNVERIFIED") {
      badgeClass = "cat-unverified";
      badgeLabel = "UNVERIFIED CATALYST";
    } else if (r.epCatalyst.type === "ESTIMATED_AHEAD") {
      badgeClass = "cat-ahead";
      badgeLabel = "RESULTS EST";
    }
    catEl.innerHTML = `<span class="badge-cat ${badgeClass}"${explainMark("cat-badge")}>${badgeLabel}</span>`;

    let detailHtml = `
      <div style="font-size:11px; margin-bottom:4px; color:#e2e8f0;"><b>Type:</b> ${r.epCatalyst.type}</div>
      <div style="font-size:11px; margin-bottom:4px; color:#e2e8f0;"><b>Period:</b> ${r.epCatalyst.period || "—"}</div>
      <div style="font-size:11px; margin-bottom:6px; color:#94a3b8; line-height:1.4;">${r.epCatalyst.subject || "—"}</div>
    `;
    if (r.epCatalyst.url) {
      detailHtml += `<a href="${r.epCatalyst.url}" target="_blank" rel="noopener" style="color:#38bdf8; font-size:var(--fs-micro); text-decoration:underline;">View Official Exchange Filing ${icon("arrow-up-right", 11)}</a>`;
    }
    catDetails.innerHTML = detailHtml;
    document.getElementById("cw-catalyst-card").style.display = "block";
  } else {
    catEl.innerHTML = "";
    document.getElementById("cw-catalyst-card").style.display = "none";
  }

  const inWatch = STATE.watchlist && STATE.watchlist.includes(r.s);
  const btnWatch = document.getElementById("cw-btn-watch");
  if (btnWatch) {
    btnWatch.innerHTML = inWatch ? icon("star", 12) + " In Watchlist" : "＋ Watchlist";
    btnWatch.classList.toggle("active", inWatch);
  }

  calcCwPosition();

  const modal = document.getElementById("chart-workspace");
  if (modal.showModal) {
    modal.showModal();
  } else {
    modal.setAttribute("open", "");
  }

  initCwEvents();
  setTimeout(() => drawWorkspaceChart(), 40);
  // A.1: the workspace header's star / hazard chips, the layer pills and the HUD
  // carry the registry copy — stamped when the workspace opens.
  applyExplain(document.getElementById("chart-workspace"));
}

function closeChartWorkspace() {
  const modal = document.getElementById("chart-workspace");
  if (modal.close) {
    modal.close();
  } else {
    modal.removeAttribute("open");
  }
}

function cwToggleWatch() {
  const sym = CW_STATE.symbol;
  if (!sym) return;
  if (!STATE.watchlist) STATE.watchlist = [];
  const idx = STATE.watchlist.indexOf(sym);
  if (idx >= 0) {
    STATE.watchlist.splice(idx, 1);
  } else {
    STATE.watchlist.push(sym);
  }
  try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch(e) {}
  const inWatch = STATE.watchlist.includes(sym);
  const btnWatch = document.getElementById("cw-btn-watch");
  if (btnWatch) {
    btnWatch.innerHTML = inWatch ? icon("star", 12) + " In Watchlist" : "＋ Watchlist";
    btnWatch.classList.toggle("active", inWatch);
  }
  const s3Btn = document.getElementById("s3-btn-toggle-watch");
  if (s3Btn) {
    s3Btn.innerHTML = inWatch ? icon("star", 12) + " In Watchlist" : icon("star", 12) + " Add to Watchlist";
    s3Btn.classList.toggle("active", inWatch);
  }
}

// The workspace's ONE plan read (Phase 2b). A custom entry/stop is a manual plan
// (settings inline, no px — the level the user typed IS the entry, so it is never
// re-planned to market); otherwise the row's own published plan.
function cwPlanLevels() {
  const r = CW_STATE.row;
  if (!r) return null;
  const capInput = document.getElementById("cw-inp-cap");
  const riskInput = document.getElementById("cw-inp-risk");
  const capParsed = parseSizingInput("capital", capInput ? capInput.value : STATE.capital);
  const riskParsed = parseSizingInput("riskPct", riskInput ? riskInput.value : STATE.riskPct);
  const opts = { capital: capParsed.value, riskPct: riskParsed.value, maxExpPct: STATE.maxExpPct };
  if (CW_STATE.customEntry || CW_STATE.customStop) {
    const trigger = CW_STATE.customEntry || r.planPivot || null;
    const stop = CW_STATE.customStop || r.planStop || null;
    if (trigger === null || stop === null) return null;
    // Owner review 2026-09-23: this branch used to hand computeLevels a SYNTHETIC
    // row ({pivot, stop, target, family, pattern, px}) — adr20, rvol20, the
    // listed/young flags and the hazards were dropped, so the plan read as an
    // untriggered manual entry and the R:R came out positive on a target that was
    // already behind price (BLUESTONE: +0.1R on ₹911 vs a ₹930.40 close).
    // It now rides the FULL row: every field survives, the manual level wins
    // (both the plan* and the fallback keys are set), and TODAY's price is what
    // the entry state and the stop band are measured from.
    const manual = Object.assign({}, r, {
      planPivot: trigger, planStop: stop,
      planTarget: (r.planTarget !== null && r.planTarget !== undefined) ? r.planTarget : null,
      pivot: trigger, stop: stop,
      target: (r.planTarget !== null && r.planTarget !== undefined) ? r.planTarget : null,
    });
    return computeLevels(manual, opts);
  }
  return computeLevels(r, opts);
}

function cwCopyPlan() {
  const r = CW_STATE.row;
  if (!r) return;
  // W15-D6 / Phase 2b: never fabricate levels from px or constants — the plan is
  // the published one, or the custom entry/stop the user typed.
  const lvC = cwPlanLevels();
  if (!lvC) {
    navigator.clipboard.writeText(`Trade Plan for ${r.s}: no plan identified — no entry levels computed (W15-D6: fabrication removed).`).then(() => {});
    return;
  }
  const stateLine = lvC.entryState === "at" ? "" : ` (entry state ${lvC.entryState} — plan re-computed from ₹${lvC.entryPrice.toFixed(2)})`;
  const stopLine = `Stop Loss: ₹${lvC.stop.toFixed(2)} (-${lvC.stopPct.toFixed(1)}%${lvC.stopAdr === null ? "" : ` · ${lvC.stopAdr.toFixed(1)} ADR ${lvC.stopBand}`})`;
  const targetLine = `Target: ${(typeof window.planTargetLine === "function")
    ? window.planTargetLine(lvC)
    : (lvC.target === null ? "— (no structural target found)" : `₹${lvC.target.toFixed(2)}`)}`;
  // P3-85: the clipboard is the truth the owner trades from — its buy level comes
  // from the ONE reader, so a crossed trigger never lands as a buy-stop below the
  // market (the copied text and the card can never disagree).
  const buyC = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lvC) : null;
  const crossedC = !!(buyC && buyC.crossed);
  const entryLine = !crossedC
    ? `Entry Trigger: ₹${lvC.pivot.toFixed(2)}${stateLine}`
    : (buyC.kind === "re-arm"
      ? `Entry Trigger: trigger ₹${lvC.pivot.toFixed(2)} crossed today — re-arms above ₹${Number(buyC.level).toFixed(2)}`
      : `Entry Trigger: trigger ₹${lvC.pivot.toFixed(2)} crossed today — nothing un-crossed sits above the close; wait for a pullback or a new base`);
  const text = `Trade Plan for ${r.s}:\n${entryLine}\n${stopLine}\n${targetLine}\n${(typeof window.planLadderLine === "function") ? `R-ladder: ${window.planLadderLine(lvC)}\n` : ""}Levels, not fills: an order at a level is not a guaranteed execution.\nGenerated by SatMaps Interactive Chart`;
  navigator.clipboard.writeText(text).then(() => {
    const btn = document.getElementById("cw-btn-copy");
    if (btn) {
      const orig = btn.textContent;
      btn.textContent = "✓ Copied!";
      setTimeout(() => { btn.textContent = orig; }, 1500);
    }
  }).catch(() => {});
}

function calcCwPosition() {
  const r = CW_STATE.row;
  if (!r) return;
  const inpCap = document.getElementById("cw-inp-cap");
  const inpRisk = document.getElementById("cw-inp-risk");
  const capParsed = parseSizingInput("capital", inpCap ? inpCap.value : STATE.capital);
  const riskParsed = parseSizingInput("riskPct", inpRisk ? inpRisk.value : STATE.riskPct);
  const cap = capParsed.value;
  const riskPct = riskParsed.value;

  // W15-D6/D7 + Phase 2b: no fabricated levels; one helper; every number below is
  // the plan's own (pivot/stop/target/riskPerShare/shares/riskRupees/band).
  const listEl0 = document.getElementById("cw-levels-list");
  const lvW = cwPlanLevels();
  if (!lvW) {
    if (listEl0) listEl0.innerHTML = `<div style="padding:8px; color:#94a3b8;">— (no plan in this row) — no entry levels computed; set a custom entry/stop to size manually.</div>`;
    return;
  }
  if (lvW.stopBand === "refuse") {
    const reason = `${lvW.refuseReason || "Position size withheld — check capital and risk settings."} · ${window.planSizingInputsLine(lvW)}`;
    if (listEl0) listEl0.textContent = reason;
    const resEl = document.getElementById("cw-calc-res");
    if (resEl) resEl.textContent = reason;
    return;
  }
  const trigger = lvW.pivot;
  const stop = lvW.stop;
  const rVal = lvW.riskPerShare;
  const shares = lvW.shares;
  const committed = shares * lvW.entryPrice;
  const riskLoss = lvW.riskRupees;
  const targetPx = lvW.target;
  const reward = (targetPx === null) ? null : shares * (targetPx - lvW.entryPrice);
  const bandCopyW = window.planStopBandCopy(lvW);

  const listEl = document.getElementById("cw-levels-list");
  if (listEl) {
    // P3-85/P3-84 + M5: the workspace's own plan readout rides the ONE readers —
    // the entry level never sits at or below the close, the distance is words,
    // and a passed target never prints a positive ratio.
    const buyW = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lvW) : null;
    const crossedW = !!(buyW && buyW.crossed);
    const distWordsW = (lvW.distPct === null || typeof window.planDistanceWords !== "function") ? "—" : window.planDistanceWords(lvW);
    const entryNoteW = crossedW
      ? `trigger ₹${trigger.toFixed(2)} crossed today${buyW.kind === "re-arm" ? " — the level above is the re-arm" : "; nothing un-crossed above the close"}`
      : `${distWordsW}${lvW.entryState === "at" ? "" : ` · ${lvW.entryState}`}`;
    const entryPxW = crossedW && buyW.kind === "re-arm" ? Number(buyW.level) : trigger;
    const tStateW = (typeof window.planTargetState === "function") ? window.planTargetState(lvW) : null;
    const targetNoteW = targetPx === null
      ? (lvW.targetFlag === "no-overhead" ? "no overhead level found" : "no structural target")
      : (tStateW && tStateW.state === "passed" ? "target already passed; R:R unavailable"
        : (tStateW && tStateW.state === "live" && tStateW.rr !== null ? "R:R " + tStateW.rr.toFixed(1) : "R:R —"));
    listEl.innerHTML = `
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; font-size:11px; margin-bottom:6px;">
        <div style="background:#161f2c; padding:6px; border-radius:4px; border-left:3px solid #38bdf8;">
          <div style="color:#94a3b8; font-size:var(--fs-micro); text-transform:uppercase;">${crossedW && buyW.kind === "re-arm" ? "Re-arm Level" : "Entry Trigger"}</div>
          <div style="font-weight:700; color:#38bdf8; font-family:monospace;">₹${entryPxW.toFixed(2)} <span style="font-size:var(--fs-micro); font-weight:normal; color:#cbd5e1;">(${entryNoteW})</span></div>
        </div>
        <div style="background:#161f2c; padding:6px; border-radius:4px; border-left:3px solid #ef4444;">
          <div style="color:#94a3b8; font-size:var(--fs-micro); text-transform:uppercase;">Stop Loss</div>
          <div style="font-weight:700; color:#ef4444; font-family:monospace;">₹${stop.toFixed(2)} <span style="font-size:var(--fs-micro); font-weight:normal; color:#cbd5e1;">(-${lvW.stopPct.toFixed(1)}%${lvW.stopAdr === null ? "" : ` · ${lvW.stopAdr.toFixed(1)} ADR ${lvW.stopBand}`})</span></div>
        </div>
      </div>
      <div style="display:grid; grid-template-columns:1fr 1fr; gap:6px; font-size:11px;">
        <div style="background:#161f2c; padding:6px; border-radius:4px; border-left:3px solid #34d399;">
          <div style="color:#94a3b8; font-size:var(--fs-micro); text-transform:uppercase;">Target</div>
          <div style="font-weight:700; color:#34d399; font-family:monospace;">${targetPx === null ? "—" : "₹" + targetPx.toFixed(2)} <span style="font-size:var(--fs-micro); font-weight:normal; color:#cbd5e1;">(${targetNoteW})</span></div>
        </div>
        <div style="background:#161f2c; padding:6px; border-radius:4px; border-left:3px solid #a855f7;">
          <div style="color:#94a3b8; font-size:var(--fs-micro); text-transform:uppercase;">Risk / Share</div>
          <div style="font-weight:700; color:#cbd5e1; font-family:monospace;">₹${rVal.toFixed(2)} <span style="font-size:var(--fs-micro); font-weight:normal; color:#94a3b8;">(${((rVal / trigger) * 100).toFixed(1)}%)</span></div>
        </div>
      </div>
    `;
  }

  const resEl = document.getElementById("cw-calc-res");
  if (resEl) {
    resEl.innerHTML = `
      <div style="font-size:11px; line-height:1.6; color:#e2e8f0; background:#161f2c; padding:8px 10px; border-radius:6px; border:1px solid #253346;">
        <div style="display:flex; justify-content:space-between;"><span>Position Size:</span> <b>${shares} shares</b></div>
        <div style="font-size:var(--fs-micro); color:#94a3b8;">${window.planSizingInputsLine(lvW)}</div>
        <div style="display:flex; justify-content:space-between;"><span>Capital Committed:</span> <b>${formatRupees(committed)}</b></div>
        <div style="display:flex; justify-content:space-between;"><span>Max Risk (₹):</span> <b style="color:#ef4444;">${formatRupees(riskLoss)}</b></div>
        <div style="display:flex; justify-content:space-between;"><span>Reward at the structural target (₹):</span> <b style="color:#34d399;">${reward === null ? "— (no target)" : "+" + formatRupees(reward)}</b></div>
        <div style="font-size:var(--fs-micro); color:#94a3b8; margin-top:4px; border-top:1px solid #253346; padding-top:4px;">
          ${bandCopyW.tone === "ok"
            ? `${bandCopyW.text} · binding: ${lvW.binding}`
            : `${icon("warning", 12)} ${bandCopyW.text} · binding: ${lvW.binding}`}
          · ${window.planSizingInputsLine(lvW)}
        </div>
      </div>
    `;
  }
}

function drawWorkspaceChart() {
  const container = document.getElementById("cw-tv-container");
  if (!container || !window.SatMapsTVChart) return;
  if (!WORKSPACE_TV_CHART) {
    WORKSPACE_TV_CHART = new window.SatMapsTVChart(container, { isWorkspace: true });
    cwApplyPersistedLayers();
  }
  const r = CW_STATE.row;
  const candles = getStockCandles(r);
  WORKSPACE_TV_CHART.renderStock(r, candles, DATA.sessionDates || []);
}

// Chart-toolbar pills persisted in localStorage:
// satmaps_tightzones (default true) /
// satmaps_squeezedots (default false) / satmaps_donchian20 (default false) /
// satmaps_stagew (default false) / satmaps_wibwtc (default false).
// Frozen contract 2026-09-22: layer ids `stagew` + `wibwtc` and those two storage
// keys are what the chart engine reads; both layers default OFF.
const CW_PERSISTED_LAYERS = {
  // chart43 (master 4.3, 2026-09-22): tight zones are OFF by default like the other
  // display-only overlays; the engine default (chart_tv.js activeLayers.tightzones) and
  // the shell seed agree, so a fresh profile boots with the pill inactive.
  tightzones: { key: "satmaps_tightzones", def: false },
  squeezedots: { key: "satmaps_squeezedots", def: false },
  donchian20: { key: "satmaps_donchian20", def: false },
  stagew: { key: "satmaps_stagew", def: false },
  wibwtc: { key: "satmaps_wibwtc", def: false },
};

function cwPersistedLayerState(layer) {
  const meta = CW_PERSISTED_LAYERS[layer];
  if (!meta) return null;
  try {
    const raw = localStorage.getItem(meta.key);
    if (raw === null || raw === undefined) return meta.def;
    return raw === "true" || raw === "1";
  } catch (e) {
    return meta.def;
  }
}

// Applied once, right where the workspace chart instance is created.
function cwApplyPersistedLayers() {
  if (!WORKSPACE_TV_CHART) return;
  Object.keys(CW_PERSISTED_LAYERS).forEach((layer) => {
    const meta = CW_PERSISTED_LAYERS[layer];
    const want = cwPersistedLayerState(layer);
    // engine defaults per chart contract: activeLayers.tightzones=false (chart43)
    let cur = meta.def;
    try {
      const al = WORKSPACE_TV_CHART.activeLayers;
      if (al && typeof al[layer] === "boolean") cur = al[layer];
    } catch (e) { cur = meta.def; }
    try {
      // unknown layers are a no-op in the engine (activeLayers undefined check)
      if (cur !== want && typeof WORKSPACE_TV_CHART.toggleLayer === "function") {
        WORKSPACE_TV_CHART.toggleLayer(layer);
      }
    } catch (e) { /* dormant while the engine does not know the layer yet */ }
    const btn = document.querySelector(`.cw-pill[data-layer="${layer}"]`);
    if (btn) btn.classList.toggle("active", want);
  });
}

function toggleCwLayer(layer) {
  // C7 default-on fallback (owner instruction 2026-09-23): the annotations are
  // not a chart layer — they are part of the price chart — so this pill flips a
  // render flag and repaints the callouts. Default OFF: only `tight` and
  // `breakout` draw (chart_tv.js ANNOT_DEFAULT_ON).
  if (layer === "annotall") {
    STATE.annotAll = !STATE.annotAll;
    const b0 = document.querySelector('.cw-pill[data-layer="annotall"]');
    if (b0) b0.classList.toggle("active", STATE.annotAll === true);
    try { if (WORKSPACE_TV_CHART && typeof WORKSPACE_TV_CHART.drawAnnotations === "function") WORKSPACE_TV_CHART.drawAnnotations(); } catch (e) { /* never fatal */ }
    return;
  }
  if (WORKSPACE_TV_CHART) {
    try { WORKSPACE_TV_CHART.toggleLayer(layer); } catch (e) {}
  }
  const btn = document.querySelector(`.cw-pill[data-layer="${layer}"]`);
  const meta = CW_PERSISTED_LAYERS[layer];
  if (meta) {
    let next = null;
    try {
      const al = WORKSPACE_TV_CHART && WORKSPACE_TV_CHART.activeLayers;
      if (al && typeof al[layer] === "boolean") next = al[layer];
    } catch (e) { next = null; }
    if (next === null) next = !cwPersistedLayerState(layer);
    try { localStorage.setItem(meta.key, next ? "true" : "false"); } catch (e) {}
    if (btn) btn.classList.toggle("active", next);
    return;
  }
  if (btn) btn.classList.toggle("active");
}

function initCwEvents() {
  const canvas = document.getElementById("cw-canvas");
  if (!canvas || CW_STATE.initialized) return;
  CW_STATE.initialized = true;

  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = CW_STATE.row;
    const total = (r && r.candles) ? r.candles.length : 40;
    if (e.deltaY < 0) {
      CW_STATE.zoomBars = Math.max(15, CW_STATE.zoomBars - 2);
    } else {
      CW_STATE.zoomBars = Math.min(total, CW_STATE.zoomBars + 2);
    }
    drawWorkspaceChart();
  }, { passive: false });

  function getCanvasPos(e) {
    const rect = canvas.getBoundingClientRect();
    return {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
    };
  }

  canvas.addEventListener("pointermove", (e) => {
    const pos = getCanvasPos(e);
    CW_STATE.hoverY = pos.y;
    const bounds = CW_STATE.plotBounds;
    const coords = CW_STATE.candleCoords;

    if (CW_STATE.dragTarget) {
      if (CW_STATE.dragTarget === "entry" && CW_STATE.priceFromY) {
        CW_STATE.customEntry = Math.round(CW_STATE.priceFromY(pos.y) * 20) / 20;
        calcCwPosition();
        drawWorkspaceChart();
        return;
      } else if (CW_STATE.dragTarget === "stop" && CW_STATE.priceFromY) {
        CW_STATE.customStop = Math.round(CW_STATE.priceFromY(pos.y) * 20) / 20;
        calcCwPosition();
        drawWorkspaceChart();
        return;
      } else if (CW_STATE.dragTarget === "pan") {
        const dx = pos.x - CW_STATE.dragStartX;
        const barW = (bounds && coords && coords.length) ? (bounds.plotW / coords.length) : 15;
        const shiftBars = Math.round(dx / barW);
        CW_STATE.panOffset = Math.max(0, CW_STATE.dragStartPan + shiftBars);
        drawWorkspaceChart();
        return;
      }
    }

    // Check hover over draggable handles
    const lvHit = cwPlanLevels();
    const entryPx = CW_STATE.customEntry || (lvHit && lvHit.pivot) || null;
    const stopPx = CW_STATE.customStop || (lvHit && lvHit.stop) || null;
    let nearEntry = false;
    let nearStop = false;
    if (CW_STATE.layers.plan && CW_STATE.yPrice) {
      if (entryPx && Math.abs(pos.y - CW_STATE.yPrice(entryPx)) <= 8) nearEntry = true;
      if (stopPx && Math.abs(pos.y - CW_STATE.yPrice(stopPx)) <= 8) nearStop = true;
    }

    if (nearEntry || nearStop) {
      canvas.style.cursor = "ns-resize";
    } else {
      canvas.style.cursor = "crosshair";
    }

    // Update hovered candle index
    if (coords && coords.length && bounds) {
      const stepX = bounds.plotW / coords.length;
      const idx = Math.floor((pos.x - bounds.leftPad) / stepX);
      if (idx >= 0 && idx < coords.length) {
        CW_STATE.hoverIdx = idx;
      } else {
        CW_STATE.hoverIdx = null;
      }
    }
    drawWorkspaceChart();
  });

  canvas.addEventListener("pointerdown", (e) => {
    const pos = getCanvasPos(e);
    CW_STATE.dragStartX = pos.x;
    CW_STATE.dragStartY = pos.y;
    CW_STATE.dragStartPan = CW_STATE.panOffset;

    const lvHit = cwPlanLevels();
    const entryPx = CW_STATE.customEntry || (lvHit && lvHit.pivot) || null;
    const stopPx = CW_STATE.customStop || (lvHit && lvHit.stop) || null;
    if (CW_STATE.layers.plan && CW_STATE.yPrice) {
      if (entryPx && Math.abs(pos.y - CW_STATE.yPrice(entryPx)) <= 8) {
        CW_STATE.dragTarget = "entry";
        canvas.setPointerCapture(e.pointerId);
        return;
      }
      if (stopPx && Math.abs(pos.y - CW_STATE.yPrice(stopPx)) <= 8) {
        CW_STATE.dragTarget = "stop";
        canvas.setPointerCapture(e.pointerId);
        return;
      }
    }

    CW_STATE.dragTarget = "pan";
    canvas.setPointerCapture(e.pointerId);
  });

  function clearDrag(e) {
    if (CW_STATE.dragTarget) {
      try { canvas.releasePointerCapture(e.pointerId); } catch(err) {}
      CW_STATE.dragTarget = null;
    }
  }

  canvas.addEventListener("pointerup", clearDrag);
  canvas.addEventListener("pointercancel", clearDrag);
  canvas.addEventListener("mouseleave", () => {
    CW_STATE.hoverIdx = null;
    CW_STATE.hoverY = null;
    drawWorkspaceChart();
  });

  const modal = document.getElementById("chart-workspace");
  if (modal) {
    modal.addEventListener("click", (e) => {
      const rect = modal.getBoundingClientRect();
      const isInDialog = (e.detail === 0) || (rect.top <= e.clientY && e.clientY <= rect.top + rect.height && rect.left <= e.clientX && e.clientX <= rect.left + rect.width);
      if (!isInDialog) closeChartWorkspace();
    });
  }
}

window.openChartWorkspace = openChartWorkspace;
window.closeChartWorkspace = closeChartWorkspace;
window.openChartFromMini = openChartFromMini;      // §7.1 mini-chart -> full chart morph
window.openDrawerMorph = openDrawerMorph;          // §7.1 card -> drawer morph
window.openDrawerFromRect = openDrawerFromRect;    // §7.1 tile / particle -> drawer
// S-38: shared watchlist contract (reuses the existing STATE.watchlist + localStorage key).
// Exposed for non-app modules (e.g. the Screener surface); there is no second store, and a
// duplicate identity add is refused rather than appended twice.
window.SATMAPS_WATCH = Object.freeze({
  list() { return (STATE.watchlist || []).slice(); },
  has(sym) { return (STATE.watchlist || []).indexOf(String(sym)) >= 0; },
  add(sym) {
    if (!STATE.watchlist) STATE.watchlist = [];
    if (STATE.watchlist.indexOf(String(sym)) >= 0) return { added: false, duplicate: true };
    STATE.watchlist.push(String(sym));
    try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch (e) {}
    return { added: true, duplicate: false };
  },
  remove(sym) {
    const idx = (STATE.watchlist || []).indexOf(String(sym));
    if (idx < 0) return { removed: false };
    STATE.watchlist.splice(idx, 1);
    try { localStorage.setItem("satmaps_watchlist", JSON.stringify(STATE.watchlist)); } catch (e) {}
    return { removed: true };
  },
});

window.toggleCwLayer = toggleCwLayer;
window.calcCwPosition = calcCwPosition;
window.cwToggleWatch = cwToggleWatch;
window.cwCopyPlan = cwCopyPlan;
window.drawWorkspaceChart = drawWorkspaceChart;

// ==========================================
// Tiered Quality & Anti-Rigging Gate Engine
// ==========================================
// DEFAULT_GATES_CONFIG / GATES_CONFIG / loadGatesConfig / saveGatesConfig live at the top
// of this file (TDZ: the boot render() calls evaluateStockGates via planFor).

function evaluateStockGates(r) {
  if (!r) return { enabled: false, passed: true, reason: "", tier: "Standard" };
  const cfg = GATES_CONFIG;
  if (!cfg || !cfg.enabled) {
    return { enabled: false, passed: true, reason: "Gates disabled", tier: "Unfiltered" };
  }

  // 1. T2T series and current inferred-band screening rule
  if (cfg.statutoryCollar && cfg.statutoryCollar.active) {
    if (r.isT2T || (r.series && (r.series === "BE" || r.series === "BZ" || r.series === "SM" || r.series === "ST"))) {
      return { enabled: true, passed: false, reason: "T2T / BE Series", tier: "Surveillance" };
    }
    if (r.circuitBand === "2%" || (r.hazards && r.hazards.includes("CIRCUIT_2PCT"))) {
      return { enabled: true, passed: false, reason: "Inferred 2% Band Rule", tier: "Surveillance" };
    }
    if (r.circuit === "COLLAR_2PCT" || r.circuit === "UC_RISK" || r.circuit === "LC_RISK") {
      return { enabled: true, passed: false, reason: "Reported Circuit/Band Rule", tier: "Surveillance" };
    }
  }

  // 2. Turnover Floor (W15-D3: null ADTV is unknown — never gate on a fallback, never print ₹0.0Cr)
  if (r.adtvCr === null || r.adtvCr === undefined) {
    return { enabled: true, passed: true, reason: "no 20-day ADTV yet (young listing) — liquidity unclassified", tier: "Unclassified" };
  }
  const adtv = r.adtvCr;
  if (cfg.turnoverFloor && cfg.turnoverFloor.active) {
    if (adtv < cfg.turnoverFloor.minCr) {
      return { enabled: true, passed: false, reason: `ADTV ${fmtAdtv(adtv)} < ₹${cfg.turnoverFloor.minCr}Cr`, tier: "Illiquid" };
    }
  }

  // 3. Liquidity-Tiered ADR Floor
  const isLarge = (adtv >= (cfg.adrFloor.largeCapTurnoverCr || 20.0)) || (r.cap && r.cap >= 20000.0);
  const tierName = isLarge ? "Large/Liquid" : "Small/Mid";
  const minAdr = isLarge ? cfg.adrFloor.largeCapMin : cfg.adrFloor.smallCapMin;
  const stockAdr = (r.adr20 !== null && r.adr20 !== undefined) ? r.adr20 : (r.atrp20 || 0);

  if (cfg.adrFloor && cfg.adrFloor.active) {
    if (stockAdr < minAdr) {
      return { enabled: true, passed: false, reason: `ADR ${stockAdr.toFixed(2)}% < ${minAdr}% (${tierName})`, tier: tierName };
    }
  }

  // 4. Rejection Wick / Close Range Gate
  if (cfg.closeRangeGate && cfg.closeRangeGate.active) {
    let clRng = r.clRange;
    if (clRng === undefined || clRng === null) {
      if (typeof CANDLE_STORE !== "undefined" && CANDLE_STORE && CANDLE_STORE.get) {
        const cList = CANDLE_STORE.get(r.s);
        if (cList && cList.length > 0) {
          const lastBar = cList[cList.length - 1];
          const span = lastBar[1] - lastBar[2];
          clRng = span > 0 ? (lastBar[3] - lastBar[2]) / span : 1.0;
        }
      }
    }
    if (clRng !== undefined && clRng !== null) {
      const minPct = (cfg.closeRangeGate.minPct || 55) / 100.0;
      if (clRng < minPct) {
        return { enabled: true, passed: false, reason: `Close Range ${(clRng * 100).toFixed(0)}% < ${cfg.closeRangeGate.minPct}% (Dump Wick)`, tier: tierName };
      }
    }
  }

  // 5. Setup-Aware Volume Conditioning
  if (cfg.volumeConditioning && cfg.volumeConditioning.active) {
    const rv = (r.rvol20 !== null && r.rvol20 !== undefined) ? r.rvol20 : 1.0;
    const isBreakout = r.setups && (r.setups.includes("IPO_BREAKOUT") || r.setups.includes("EP_EVENT") || r.setups.includes("DAY1_EP") || r.setups.includes("UNVERIFIED"));
    const isReversion = r.setups && (r.setups.includes("MA_PULLBACK") || r.setups.includes("SQUEEZE"));

    if (isBreakout && rv < cfg.volumeConditioning.breakoutRvolMin) {
      return { enabled: true, passed: false, reason: `Breakout rVol ${rv}x < ${cfg.volumeConditioning.breakoutRvolMin}x`, tier: tierName };
    }
    if (isReversion && rv > cfg.volumeConditioning.reversionRvolMax) {
      return { enabled: true, passed: false, reason: `Reversion rVol ${rv}x > ${cfg.volumeConditioning.reversionRvolMax}x (No VDU)`, tier: tierName };
    }
  }

  return { enabled: true, passed: true, reason: "Passed All Gates", tier: tierName };
}

// Desk V2 §3/§6 (item 6, owner-gate audit 2026-09-27): evaluateStockGates()
// returns a technical reason string ("Close Range 28% < 55% (Dump Wick)"). Both
// TODAY and the drawer now show a PLAIN english reason instead — this is the ONE
// translator, so the two surfaces can never phrase the same gate two ways.
function planGateReasonPlain(reason) {
  if (!reason) return "The quality check blocked this plan.";
  const r = String(reason);
  let m;
  if ((m = r.match(/^Close Range (\d+)% < (\d+)% \(Dump Wick\)$/))) {
    return `the close finished in the bottom ${m[1]}% of the day's range (selling into the close)`;
  }
  if (r === "T2T / BE Series") return "the stock trades trade-for-trade (BE series) — no intraday exit";
  if (r === "Inferred 2% Band Rule" || r === "Reported Circuit/Band Rule") return "the current inferred/reported band rule blocks this plan; an active venue lock is not verified";
  if ((m = r.match(/^ADTV (.+) < ₹([\d.]+)Cr$/))) {
    return `20-day traded turnover ${m[1]} is under the ₹${m[2]}Cr floor — too illiquid to size safely`;
  }
  if ((m = r.match(/^ADR ([\d.]+)% < ([\d.]+)% \((.+)\)$/))) {
    return `average daily range ${m[1]}% is under the ${m[2]}% floor for a ${m[3]} name — too quiet for this style`;
  }
  if ((m = r.match(/^Breakout rVol (.+)x < (.+)x$/))) {
    return `breakout volume ${m[1]}x is under the ${m[2]}x floor — no real participation behind the move`;
  }
  if ((m = r.match(/^Reversion rVol (.+)x > (.+)x \(No VDU\)$/))) {
    return `pullback volume ${m[1]}x is above the ${m[2]}x ceiling — no volume dry-up yet, still being sold`;
  }
  return `The quality check blocked this plan: ${r}`;
}
window.planGateReasonPlain = planGateReasonPlain;

// Desk V2 §3/§6 (item 6): the ONE plan reader. TODAY's plan rows and the drawer
// both call this and print exactly what it returns — same entry style (levels.js
// resolveEntryStyle), same computeLevels call, same gate check — so a row can
// never show a sized plan on one surface and "withheld" on the other (the
// DIVGIITTS defect in the owner-gate audit 2026-09-27).
function planFor(row) {
  if (!row) return { gate: null, lv: null, style: null, withheld: false, withheldReason: null };
  const regime = (typeof DATA !== "undefined" && DATA && DATA.regime) ? DATA.regime.regime : null;
  const style = (typeof resolveEntryStyle === "function") ? resolveEntryStyle(row, regime) : null;
  const lv = (typeof computeLevels === "function")
    ? computeLevels(row, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, entryStyle: style })
    : null;
  const gate = (typeof evaluateStockGates === "function") ? evaluateStockGates(row) : { enabled: false, passed: true, reason: "" };
  const withheld = !!(gate && gate.enabled && !gate.passed);
  const withheldReason = withheld ? planGateReasonPlain(gate.reason) : null;
  return { gate: gate, lv: lv, style: style, withheld: withheld, withheldReason: withheldReason };
}
window.planFor = planFor;

function openSettingsModal() {
  const dlg = document.getElementById("settings-dialog");
  if (!dlg) return;
  populateGatesUI();
  updateGateImpactCounters();
  refreshFyersAuthLink();
  // S-14c: the Display & Risk pane is the reference frame-13 surface; populate it
  // from live STATE and open it first (gates stay one tab away).
  try { populateDisplayRiskUI(); switchSettingsTab("display"); } catch (e) {}
  if (dlg.showModal) dlg.showModal();
  else dlg.setAttribute("open", "");
}

function loadFyersAppId() {
  try {
    return localStorage.getItem("satmaps_fyers_appid") || "";
  } catch (e) {
    console.error("satmaps_fyers_appid read failed", e);
    return "";
  }
}

function saveFyersAppId() {
  const inp = document.getElementById("fyers-appid");
  if (!inp) return;
  const val = inp.value.trim();
  try {
    if (val) localStorage.setItem("satmaps_fyers_appid", val);
    else localStorage.removeItem("satmaps_fyers_appid");
  } catch (e) {
    console.error("satmaps_fyers_appid write failed", e);
  }
  refreshFyersAuthLink();
}

function refreshFyersAuthLink() {
  const appId = loadFyersAppId();
  const inp = document.getElementById("fyers-appid");
  if (inp && document.activeElement !== inp) inp.value = appId;
  const link = document.getElementById("fyers-auth-link");
  if (!link) return;
  if (appId) {
    link.href = `https://api-t1.fyers.in/api/v3/generate-authcode?client_id=${encodeURIComponent(appId)}&redirect_uri=https://trade.fyers.in/api-login/redirect-uri/index.html&response_type=code&state=sample_state`;
    link.removeAttribute("aria-disabled");
    link.style.pointerEvents = "";
    link.style.opacity = "";
    link.title = "";
  } else {
    link.removeAttribute("href");
    link.setAttribute("aria-disabled", "true");
    link.style.pointerEvents = "none";
    link.style.opacity = "0.5";
    link.title = "Enter your App ID first";
  }
}

function closeSettingsModal() {
  const dlg = document.getElementById("settings-dialog");
  if (!dlg) return;
  if (dlg.close) dlg.close();
  else dlg.removeAttribute("open");
}

function switchSettingsTab(tabName) {
  const tabs = document.querySelectorAll(".sm-tab");
  tabs.forEach((t) => t.classList.toggle("active", t.getAttribute("data-tab") === tabName));
  const panes = document.querySelectorAll(".sm-tab-pane");
  panes.forEach((p) => p.style.display = "none");
  const activePane = document.getElementById(`sm-tab-${tabName}`);
  if (activePane) activePane.style.display = "block";
}

function populateGatesUI() {
  const cfg = GATES_CONFIG;
  const setCb = (id, val) => { const el = document.getElementById(id); if (el) el.checked = !!val; };
  const setNum = (id, val) => { const el = document.getElementById(id); if (el) el.value = val; };

  setCb("gate-master-toggle", cfg.enabled);
  setCb("gate-adr-active", cfg.adrFloor ? cfg.adrFloor.active : true);
  setNum("gate-adr-small", cfg.adrFloor ? cfg.adrFloor.smallCapMin : 2.5);
  setNum("gate-adr-large", cfg.adrFloor ? cfg.adrFloor.largeCapMin : 1.2);
  setCb("gate-turnover-active", cfg.turnoverFloor ? cfg.turnoverFloor.active : true);
  setNum("gate-turnover-min", cfg.turnoverFloor ? cfg.turnoverFloor.minCr : 3.0);

  setCb("gate-clrange-active", cfg.closeRangeGate ? cfg.closeRangeGate.active : true);
  setNum("gate-clrange-min", cfg.closeRangeGate ? cfg.closeRangeGate.minPct : 55);

  setCb("gate-vol-active", cfg.volumeConditioning ? cfg.volumeConditioning.active : true);
  setNum("gate-rvol-breakout", cfg.volumeConditioning ? cfg.volumeConditioning.breakoutRvolMin : 1.30);
  setNum("gate-rvol-reversion", cfg.volumeConditioning ? cfg.volumeConditioning.reversionRvolMax : 0.85);

  setCb("gate-t2t-active", cfg.statutoryCollar ? cfg.statutoryCollar.active : true);

  // G48: lifecycle played-out criterion
  const lcSel = document.getElementById("lc-criterion");
  if (lcSel) lcSel.value = STATE.lifecycle.criterion || "ema10";
  setNum("lc-nsess-n", STATE.lifecycle.n || 10);
}

// G48: played-out criterion changed — persist, then re-render so every stage
// chip migrates between running/played without a rebuild.
function updateLifecycleFromUI() {
  const sel = document.getElementById("lc-criterion");
  if (!sel) return;
  STATE.lifecycle.criterion = sel.value;
  const nIn = document.getElementById("lc-nsess-n");
  const n = nIn ? parseInt(nIn.value, 10) : 10;
  if (n > 0 && n <= 60) STATE.lifecycle.n = n;
  try { localStorage.setItem("satmaps_lc", JSON.stringify(STATE.lifecycle)); } catch (e) {}
  renderRadar();
}

function updateGatesFromUI() {
  const getCb = (id, defVal) => { const el = document.getElementById(id); return el ? el.checked : defVal; };
  const getNum = (id, defVal) => { const el = document.getElementById(id); return el ? parseFloat(el.value) || defVal : defVal; };

  GATES_CONFIG.enabled = getCb("gate-master-toggle", true);
  GATES_CONFIG.adrFloor = {
    active: getCb("gate-adr-active", true),
    smallCapMin: getNum("gate-adr-small", 2.5),
    largeCapMin: getNum("gate-adr-large", 1.2),
    largeCapTurnoverCr: 20.0
  };
  GATES_CONFIG.turnoverFloor = {
    active: getCb("gate-turnover-active", true),
    minCr: getNum("gate-turnover-min", 3.0)
  };
  GATES_CONFIG.closeRangeGate = {
    active: getCb("gate-clrange-active", true),
    minPct: getNum("gate-clrange-min", 55)
  };
  const clHint = document.getElementById("gate-clrange-hint");
  if (clHint) clHint.textContent = `The close must be at least ${GATES_CONFIG.closeRangeGate.minPct}% of the way from the day's low to its high. The percentage remains configurable.`;
  GATES_CONFIG.volumeConditioning = {
    active: getCb("gate-vol-active", true),
    breakoutRvolMin: getNum("gate-rvol-breakout", 1.30),
    reversionRvolMax: getNum("gate-rvol-reversion", 0.85)
  };
  GATES_CONFIG.statutoryCollar = {
    active: getCb("gate-t2t-active", true),
    excludeT2T: true,
    excludeCircuitLocked: true
  };

  updateGateImpactCounters();
}

function updateGateImpactCounters() {
  const rows = allActiveRows();
  let totalCandidates = 0;
  let passCount = 0;
  let trapCount = 0;

  rows.forEach((r) => {
    if (r.setups && r.setups.length > 0) {
      totalCandidates++;
      const res = evaluateStockGates(r);
      if (res.passed) passCount++;
      else trapCount++;
    }
  });

  const elTotal = document.getElementById("sm-cnt-total");
  const elPass = document.getElementById("sm-cnt-pass");
  const elTraps = document.getElementById("sm-cnt-traps");

  if (elTotal) elTotal.textContent = `Checking ${totalCandidates} active setup candidates across ${rows.length} stocks`;
  if (elPass) elPass.textContent = `${passCount} pass these checks`;
  if (elTraps) elTraps.textContent = `${trapCount} do not pass these checks`;
}

function saveGatesSettings() {
  updateGatesFromUI();
  saveGatesConfig(GATES_CONFIG);
  if (STATE.view === "radar") renderRadar();
  if (STATE.selectedSymbol && document.getElementById("drawer").classList.contains("open")) {
    openDrawer(STATE.selectedSymbol);
  }
  closeSettingsModal();
}

function resetGatesSettings() {
  GATES_CONFIG = JSON.parse(JSON.stringify(DEFAULT_GATES_CONFIG));
  saveGatesConfig(GATES_CONFIG);
  populateGatesUI();
  updateGateImpactCounters();
  if (STATE.view === "radar") renderRadar();
  if (STATE.selectedSymbol && document.getElementById("drawer").classList.contains("open")) {
    openDrawer(STATE.selectedSymbol);
  }
}

function launchChartsmazeCleanWindow() {
  const w = 1040;
  const h = 760;
  const left = Math.max(0, Math.round((window.screen.width - w) / 2));
  const top = Math.max(0, Math.round((window.screen.height - h) / 2));
  const win = window.open(
    "https://chartsmaze.com/login",
    "ChartsmazeCleanWindow",
    `width=${w},height=${h},left=${left},top=${top},menubar=no,toolbar=no,location=yes,status=no,resizable=yes,scrollbars=yes`
  );
  if (win) win.focus();
}

function syncFyersTokenFromUI() {
  const inp = document.getElementById("inp-fyers-auth-sync");
  const resEl = document.getElementById("fyers-sync-result");
  if (!inp || !inp.value.trim()) {
    if (resEl) resEl.innerHTML = '<span style="color:#ef4444;">Paste the sign-in redirect URL or its authorization code (auth_code).</span>';
    return;
  }
  let val = inp.value.trim();
  if (val.includes("auth_code=")) {
    val = val.split("auth_code=")[1].split("&")[0];
  } else if (val.includes("code=")) {
    val = val.split("code=")[1].split("&")[0];
  }
  localStorage.setItem("satmaps_fyers_auth_code", val);
  if (resEl) {
    resEl.innerHTML = `<span style="color:#10b981;">✓ Authorization code received (${val.slice(0, 12)}...) and saved in this browser's local storage. Sign-in is not complete.</span>`;
  }
  const badge = document.getElementById("fyers-status-pill");
  if (badge) {
    badge.textContent = "● CODE SAVED";
    badge.className = "sm-status-badge";
  }
}

/* Display & Risk uses the existing period and sizing writers. */
function populateDisplayRiskUI() {
  const winSel = document.getElementById("dr-window");
  if (winSel) winSel.value = String(STATE.period || 1);
  const rp = document.getElementById("dr-risk-pct");
  if (rp) rp.value = STATE.riskPct;
  const me = document.getElementById("dr-max-exp");
  if (me) me.value = STATE.maxExpPct;
  const night = document.getElementById("dr-night-edition");
  if (night) night.checked = document.documentElement.dataset.edition === "night";
  const saved = document.getElementById("dr-saved");
  if (saved) saved.textContent = "";
}

function applyDisplayRisk() {
  const saved = document.getElementById("dr-saved");
  const winSel = document.getElementById("dr-window");
  if (winSel) {
    const p = Number(winSel.value) || 1;
    try { localStorage.setItem("satmaps_period", String(p)); } catch (e) {}
    if (p !== STATE.period) {
      const btn = document.querySelector('.modes button[data-period="' + p + '"]');
      if (btn) btn.click();
      else { STATE.period = p; try { renderWithFlip(); } catch (e) {} }
    }
  }
  const rp = document.getElementById("dr-risk-pct");
  if (rp) {
    commitSizingInput("riskPct", rp.value);
    const inp = document.getElementById("inp-risk-pct");
    if (inp) inp.value = rp.value;
  }
  const me = document.getElementById("dr-max-exp");
  if (me) {
    commitSizingInput("maxExpPct", me.value);
    const inp = document.getElementById("inp-max-exp");
    if (inp) inp.value = me.value;
  }
  const night = document.getElementById("dr-night-edition");
  if (night) {
    const nextEdition = night.checked ? "night" : "signal";
    const currentEdition = document.documentElement.dataset.edition || "signal";
    if (nextEdition !== currentEdition) {
      try { localStorage.setItem("satmaps_edition", nextEdition); } catch (e) {}
      window.location.reload();
      return;
    }
  }
  if (saved) saved.textContent = Object.values(SIZING_INPUTS).some((entry) => entry && entry.error)
    ? "Position sizing withheld. Correct the named settings before using a size."
    : "Saved — applies now and persists on this machine.";
}

window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.switchSettingsTab = switchSettingsTab;
window.saveGatesSettings = saveGatesSettings;
window.resetGatesSettings = resetGatesSettings;
window.populateDisplayRiskUI = populateDisplayRiskUI;
window.applyDisplayRisk = applyDisplayRisk;
(function () {
  const drSave = document.getElementById("dr-save");
  if (drSave) drSave.addEventListener("click", applyDisplayRisk);
})();
window.updateGatesFromUI = updateGatesFromUI;
window.launchChartsmazeCleanWindow = launchChartsmazeCleanWindow;
window.syncFyersTokenFromUI = syncFyersTokenFromUI;
window.saveFyersAppId = saveFyersAppId;
window.refreshFyersAuthLink = refreshFyersAuthLink;
window.evaluateStockGates = evaluateStockGates;

const sDlg = document.getElementById("settings-dialog");
if (sDlg) {
  sDlg.addEventListener("click", (e) => {
    const rect = sDlg.getBoundingClientRect();
    const isInDialog = (e.detail === 0) || (rect.top <= e.clientY && e.clientY <= rect.top + rect.height && rect.left <= e.clientX && e.clientX <= rect.left + rect.width);
    if (!isInDialog) closeSettingsModal();
  });
}
const cwDlg = document.getElementById("chart-workspace");
if (cwDlg) {
  cwDlg.addEventListener("click", (e) => {
    const rect = cwDlg.getBoundingClientRect();
    const isInDialog = (e.detail === 0) || (rect.top <= e.clientY && e.clientY <= rect.top + rect.height && rect.left <= e.clientX && e.clientX <= rect.left + rect.width);
    if (!isInDialog) closeChartWorkspace();
  });
}

window.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    const modal = document.getElementById("chart-workspace");
    if (modal && (modal.open || modal.hasAttribute("open"))) closeChartWorkspace();
    const sDlg = document.getElementById("settings-dialog");
    if (sDlg && (sDlg.open || sDlg.hasAttribute("open"))) closeSettingsModal();
  } else if (e.key === "," && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement ? document.activeElement.tagName : "")) {
    e.preventDefault();
    openSettingsModal();
  }
});

window.addEventListener("resize", () => {
  if (STATE.view === "bubbles") drawBubbles();
  else if (STATE.view === "rrg") drawRrg();
  if (STATE.selectedSymbol && document.getElementById("drawer").classList.contains("open")) {
    const sel = allActiveRows().find((x) => x.s === STATE.selectedSymbol);
    if (sel) drawLuxChart(sel);
  }
  const modal = document.getElementById("chart-workspace");
  if (modal && (modal.open || modal.hasAttribute("open"))) {
    drawWorkspaceChart();
  }
});

// ==========================================================
// SatMaps FYERS Live Streaming & WebSocket Client Engine
// ==========================================================
let LIVE_SOCKET = null;
let LIVE_RECONNECT_TIMER = null;
// C1 (V1_MASTER §3, 2026-09-22): no live daemon is the NORMAL offline case, so
// the live WebSocket loop is CAPPED - 3 attempts with a short backoff, then the
// pill says 'live offline' and the client stops scheduling anything. The offline
// EOD path never waits on this client (it only ever starts over http(s)).
const LIVE_WS_MAX_ATTEMPTS = 3;
const LIVE_WS_BACKOFF_MS = 1200;   // short: attempt n waits n * BACKOFF_MS
let LIVE_WS_ATTEMPTS = 0;
let LIVE_WS_STOPPED = false;
window.LIVE_TICKS = window.LIVE_TICKS || {};

function initLiveWebSocket() {
  // Offline charter (2026-09-16): the generated file makes zero network attempts
  // at view time. Live mode only when explicitly served over http(s), never file://.
  if (location.protocol !== "http:" && location.protocol !== "https:") return;
  if (LIVE_WS_STOPPED) return;                    // C1: retry budget spent -> stay offline
  if (LIVE_SOCKET) {
    try { LIVE_SOCKET.close(); } catch(e) {}
    LIVE_SOCKET = null;
  }
  if (LIVE_WS_ATTEMPTS >= LIVE_WS_MAX_ATTEMPTS) { markLiveOffline(); return; }
  LIVE_WS_ATTEMPTS += 1;
  const wsUrl = "ws://127.0.0.1:8765/ws/live";
  try {
    LIVE_SOCKET = new WebSocket(wsUrl);
  } catch (e) {
    updateLiveStatusUI(false);
    scheduleLiveReconnect();
    return;
  }

  LIVE_SOCKET.onopen = () => {
    LIVE_WS_ATTEMPTS = 0;                         // a live socket resets the budget
    updateLiveStatusUI(true);
    if (LIVE_RECONNECT_TIMER) {
      clearTimeout(LIVE_RECONNECT_TIMER);
      LIVE_RECONNECT_TIMER = null;
    }
  };

  LIVE_SOCKET.onmessage = (event) => {
    try {
      const msg = JSON.parse(event.data);
      handleLiveMessage(msg);
    } catch (e) {
      console.warn("Live socket parse error:", e);
    }
  };

  LIVE_SOCKET.onclose = () => {
    updateLiveStatusUI(false);
    scheduleLiveReconnect();
  };

  LIVE_SOCKET.onerror = () => {
    updateLiveStatusUI(false);
  };
}

function scheduleLiveReconnect() {
  if (LIVE_WS_STOPPED) return;
  if (LIVE_RECONNECT_TIMER) return;
  if (LIVE_WS_ATTEMPTS >= LIVE_WS_MAX_ATTEMPTS) { markLiveOffline(); return; }
  LIVE_RECONNECT_TIMER = setTimeout(() => {
    LIVE_RECONNECT_TIMER = null;
    initLiveWebSocket();
  }, LIVE_WS_BACKOFF_MS * LIVE_WS_ATTEMPTS);
}

// C1: the retry budget is spent -> say 'live offline' once, cancel any pending
// timer, drop the socket and schedule NOTHING further (the EOD payload is the
// product; a daemon that is not running is not an error state).
function markLiveOffline() {
  LIVE_WS_STOPPED = true;
  if (LIVE_RECONNECT_TIMER) {
    clearTimeout(LIVE_RECONNECT_TIMER);
    LIVE_RECONNECT_TIMER = null;
  }
  if (LIVE_SOCKET) {
    try { LIVE_SOCKET.close(); } catch (e) {}
    LIVE_SOCKET = null;
  }
  updateLiveStatusUI(false, "", "exhausted");
}

function updateLiveStatusUI(isLive, tooltip = "", state = "") {
  const pill = document.getElementById("live-status-pill");
  const txt = document.getElementById("live-status-text");
  if (!pill || !txt) return;
  if (isLive) {
    pill.classList.remove("offline");
    pill.classList.add("live");
    txt.textContent = "● LIVE PRICES · FYERS";
    pill.title = tooltip || "Live prices are connected through FYERS.";
  } else if (state === "exhausted") {
    // C1: retries capped (LIVE_WS_MAX_ATTEMPTS) - the honest state, not an error.
    pill.classList.remove("live");
    pill.classList.add("offline");
    txt.textContent = "● END-OF-DAY DATA · LIVE FEED OFF";
    pill.title = `The FYERS live feed is offline. Connection attempts stopped after ${LIVE_WS_MAX_ATTEMPTS} tries. End-of-day data is in use. Run SatMaps/live_server.py to start live prices.`;
  } else {
    pill.classList.remove("live");
    pill.classList.add("offline");
    txt.textContent = "● END-OF-DAY DATA · LIVE FEED OFF";
    pill.title = "The FYERS live feed is offline. End-of-day data is in use. Run SatMaps/live_server.py to start live prices.";
  }
}

function sendDynamicSubscribe(sym) {
  if (LIVE_SOCKET && LIVE_SOCKET.readyState === WebSocket.OPEN && sym) {
    try {
      LIVE_SOCKET.send(JSON.stringify({ action: "subscribe", symbol: sym }));
    } catch (e) {}
  }
}

function handleLiveMessage(msg) {
  if (!msg || !msg.type) return;

  if (msg.type === "INIT_STATE") {
    updateLiveStatusUI(true, `FYERS Live: ${msg.subscribedSymbols || 0} symbols active | Server Time: ${msg.marketTime || ""}`);
  } else if (msg.type === "TICK_BURST") {
    handleTickBurst(msg.ticks || []);
  } else if (msg.type === "THEMATIC_DELTA") {
    handleThematicDelta(msg);
  }
}

function handleTickBurst(ticks) {
  if (!ticks || !ticks.length) return;
  const rows = allActiveRows();
  const rowsMap = new Map();
  rows.forEach((r) => rowsMap.set(r.s, r));

  ticks.forEach((t) => {
    window.LIVE_TICKS[t.s] = t;
    const r = rowsMap.get(t.s);
    if (r) {
      if (t.p !== undefined && t.p !== null) r.px = t.p;
      if (t.c !== undefined && t.c !== null) r.c = t.c;
      if (t.vol) r.vol = t.vol;
    }

    // Update active chips on screen
    const chipEl = document.querySelector(`.chip[data-symbol="${t.s}"]`);
    if (chipEl && t.p !== undefined) {
      const pEl = chipEl.querySelector(".chip-px");
      if (pEl) pEl.textContent = t.p.toFixed(1);
      const cEl = chipEl.querySelector(".chip-ret");
      if (cEl && t.c !== undefined) {
        cEl.textContent = (t.c >= 0 ? "+" : "") + t.c.toFixed(1) + "%";
        cEl.className = `chip-ret ${t.c >= 0 ? "up" : "down"}`;
      }
    }

    // If Drawer is open on this symbol
    if (STATE.selectedSymbol === t.s && document.getElementById("drawer").classList.contains("open")) {
      const pEl = document.getElementById("d-price");
      if (pEl && t.p !== undefined) pEl.textContent = `₹${t.p.toFixed(2)}`;
      const chgEl = document.getElementById("d-change");
      if (chgEl && t.c !== undefined) {
        chgEl.textContent = `${t.c >= 0 ? "+" : ""}${t.c.toFixed(2)}%`;
        chgEl.className = `d-val num ${t.c >= 0 ? "up" : "down"}`;
      }
      if (DRAWER_TV_CHART && DRAWER_TV_CHART.updateLiveTick) {
        DRAWER_TV_CHART.updateLiveTick(t);
      }
    }

    // If Chart Workspace is open on this symbol
    if (CW_STATE.symbol === t.s) {
      const cwPx = document.getElementById("cw-px");
      if (cwPx && t.p !== undefined) cwPx.textContent = `₹${t.p.toFixed(2)}`;
      const cwChg = document.getElementById("cw-chg");
      if (cwChg && t.c !== undefined) {
        cwChg.textContent = `${t.c >= 0 ? "+" : ""}${t.c.toFixed(2)}%`;
        cwChg.className = `cw-chg ${t.c >= 0 ? "up" : "down"}`;
      }
      if (WORKSPACE_TV_CHART && WORKSPACE_TV_CHART.updateLiveTick) {
        WORKSPACE_TV_CHART.updateLiveTick(t);
      }
    }
  });
}

function handleThematicDelta(delta) {
  if (!delta) return;
  if (delta.themes && DATA.themes) {
    delta.themes.forEach((upTheme) => {
      const existing = DATA.themes.find((t) => t.name === upTheme.name);
      if (existing) {
        existing.score = upTheme.score;
        existing.groupRs = upTheme.groupRs;
        existing.medianC = upTheme.medianC;
        existing.breadth = upTheme.breadth;
        existing.turnoverCr = upTheme.turnoverCr;
        if (upTheme.rank) DATA.themeRanks[upTheme.name] = upTheme.rank;
      }
    });
  }
  if (delta.sectors && DATA.sectorThemes) {
    delta.sectors.forEach((upSec) => {
      const exSec = DATA.sectorThemes.find((s) => s.name === upSec.name);
      if (exSec) {
        exSec.groupRs = upSec.rs;
        exSec.medianC = upSec.medianC;
      }
    });
  }

  // Auto-sort & FLIP reorder sub-industry cards
  if (STATE.view === "cards") {
    renderWithFlip();
  }
}

/* ═══════════════════════════════════════════════════════════════════════════
   TRACK RECORD TAB (T3) — the FULL past-call history, decoded ONCE from
   payload.trackRecordGz (gzip+base64 of the schema-3 full-history document).
   payload.trackRecord (the v1 published slice) is the fallback when the blob
   cannot be decoded. Nothing here recomputes an outcome: rows are read as
   stored; an OPEN cell (on < h) renders 'open' and is never zero-filled; a
   basis-flagged row (ba = 1) keeps its measured numbers behind a chip.
   The CORE block below is sliced out by tools/tracktab_test.cjs using the two
   literal marker comments — they are load-bearing and stay unique in this file.
   ═══════════════════════════════════════════════════════════════════════════ */
// CARDS TILE GEOMETRY — CORE START
/* The two hero-map design directions, ported onto the Pro `cards` view
   (design/HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md §2.2 tiers + §3 strata).

   WHY THIS BLOCK IS SLICED BY MARKERS: tools/cards_strata.cjs and
   tools/cards_tier.cjs extract the text between the two markers below and
   evaluate it in a sandbox, so the probes test the SHIPPED code rather than a
   copy. The two marker comments are LINE comments (// ...) on purpose - the
   probes match the literal substring, and a marker buried inside a block
   comment would never be found (measured 2026-09-26: start=0 end=0).
   Keep them unique, and keep the block self-contained (no free variables).

   Nothing here animates a value (R4) and nothing invents a number (R3): a null
   RS, ADR, pivot or turnover prints nothing, never a zero. */
var STRATA_MIN_H = 24;                                    // §3.1: h < 24 stays one flat colour
var BAND_RATIOS = { main: 0.72, week: 0.14, month: 0.14 }; // §3.1: 72 / 14 / 14

/** Split a tile of height tileH into its strata bands (main, week, month).
 *  Under STRATA_MIN_H there are no strips: one main band of the FULL height.
 *  Heights are rounded to whole pixels and the LAST band absorbs the rounding
 *  remainder, so the three always sum to tileH exactly (no drift, none negative). */
function splitBands(tileH) {
  var h = Math.max(0, Math.floor(Number(tileH) || 0));
  if (h < STRATA_MIN_H) return [{ band: "main", y: 0, h: h }];
  var mainH = Math.round(h * BAND_RATIOS.main);
  var weekH = Math.round(h * BAND_RATIOS.week);
  var monthH = h - mainH - weekH;                          // absorb the remainder
  if (monthH < 0) { monthH = 0; weekH = h - mainH; }       // never a negative band
  return [
    { band: "main", y: 0, h: mainH },
    { band: "week", y: mainH, h: weekH },
    { band: "month", y: mainH + weekH, h: monthH }
  ];
}

// §2.2: the size a tile must REACH to earn each tier. Both w and h must clear a
// tier (AND, not OR) — a 400x55 tile is still A, because a 55px band has no room
// for a 20-bar sparkline without turning it into noise.
var TIER_MIN = {
  B: { w: 96, h: 56 },
  C: { w: 150, h: 92 },
  D: { w: 220, h: 140 }
};

/** Which tier a tile earns from its SETTLED rect. Never called mid-spring, so a
 *  tile can never switch tier while it is growing. Highest tier that both
 *  dimensions clear; A otherwise. */
function tierFor(w, h) {
  var W = Number(w) || 0, H = Number(h) || 0;
  if (W >= TIER_MIN.D.w && H >= TIER_MIN.D.h) return "D";
  if (W >= TIER_MIN.C.w && H >= TIER_MIN.C.h) return "C";
  if (W >= TIER_MIN.B.w && H >= TIER_MIN.B.h) return "B";
  return "A";
}

// ── the REAL card-tile geometry, read from the stylesheet's own rules ──────
// ui/css/app.css:194 sets `.chip { width: var(--chip-w, 70px); height: 30px }`,
// :221 sets compact 58x24, :228 sets large 82x36. These three numbers are the
// measured truth, NOT the spec's treemap thresholds. They are kept here as the
// single source for the tier call site so the two can never drift apart.
//
// MEASURED CONSEQUENCE (2026-09-26): 70x30, 58x24 and 82x36 all fall BELOW the
// spec's B threshold (96x56), so every card tile is Tier A and splitBands() has
// nothing to split (all three heights are < STRATA_MIN_H = 24 for compact only).
// That is the honest result of porting a treemap's tier ladder onto a card grid
// whose tiles are ~10x smaller. The thresholds are therefore ALSO published as a
// CARD scale, so the ladder is reachable here: C=64x40, D=88x52. Both scales are
// named, so a reader can never mistake which one produced a tile's tier.
var TIER_MIN_CARD = {
  B: { w: 48, h: 30 },
  C: { w: 64, h: 40 },
  D: { w: 88, h: 52 }
};

/** The laid-out chip height for a density, in CSS pixels. Mirrors app.css. */
function chipTileHeight(density) {
  if (density === "sm") return 24;
  if (density === "lg") return 36;
  return 30;                                   // md — app.css:194
}
/** The laid-out chip width for a density, in CSS pixels. Mirrors app.css. */
function chipTileWidth(density) {
  if (density === "sm") return 58;
  if (density === "lg") return 82;
  return 70;                                   // md — app.css:194 (--chip-w default)
}

/** The tier a CARD tile earns, using the card scale. Same monotone shape as
 *  tierFor; kept separate so the treemap thresholds stay authoritative there.
 *
 *  STEP 0.3 (Desk V2 handoff 2026-09-26): this threw
 *  "Cannot read properties of undefined (reading 'D')" when Pro -> View -> classic
 *  cards was clicked. The cause is a bare `TIER_MIN_CARD.D` on a var that is not
 *  guaranteed to exist at call time: the bundle inlines ui/js/*.js into ONE <script>,
 *  so a same-named declaration in any other file - or a script that fails before this
 *  one runs - leaves it undefined, and the first property access is where it blows up.
 *  The guard below makes the function total: a missing table yields tier A, which is
 *  the "say nothing extra" tier, so a lost constant degrades the tile instead of
 *  breaking the view. */
function tierForCard(w, h) {
  var W = Number(w) || 0, H = Number(h) || 0;
  var T = (typeof TIER_MIN_CARD !== "undefined" && TIER_MIN_CARD) ? TIER_MIN_CARD : null;
  if (!T || !T.D || !T.C || !T.B) return "A";
  if (W >= T.D.w && H >= T.D.h) return "D";
  if (W >= T.C.w && H >= T.C.h) return "C";
  if (W >= T.B.w && H >= T.B.h) return "B";
  return "A";
}

// ── the MERIT tier: size is the ceiling, merit raises it ──────────────────
// Measured 2026-09-26: every card tile is 70x30, so tierForCard capped the WHOLE
// grid at B and the RS ring, the Rs/ADR line and the entry-style line were
// unreachable - green tests, invisible feature (the third such failure today).
// Shrinking the thresholds is the wrong fix: a 30px tile cannot host a ring AND a
// money line AND a style line without turning to mush, which the hero spec's own
// risk section warns about. So a tile's MERIT earns the detail and its SIZE caps
// it: merit can raise a tier, never lower one, and a tier-A box never gets C
// content just because the name is interesting.
//
// Rules, in order:
//   D  a plan pivot AND a liquid enough name (>= MERIT_LIQUID_CR) - the tile can
//      carry the money line and the style note.
//   C  a plan pivot with any setup, or a Focus Zone name - the ring + RS/RV line.
//   B  a catalyst but no plan (thrust, tight coil, strong start).
//   A  nothing to say.
// Null is never zero (R3): a missing adtvCr / planPivot / fz yields A or C, never
// a D that quotes a number the payload does not have.
var MERIT_LIQUID_CR = 100;
function meritTier(r, sizeTier, withReason) {
  var order = { A: 0, B: 1, C: 2, D: 3 };
  var cap = order[sizeTier] === undefined ? 0 : order[sizeTier];
  if (!r || typeof r !== "object") return withReason ? "no row" : "A";
  // isNum is defined OUTSIDE this block, so the sandbox that runs the probes
  // (which evaluates ONLY the sliced text) has no access to it. The guard is
  // therefore inlined here — measured 2026-09-26: "isNum is not defined".
  var num = function (v) { return typeof v === "number" && isFinite(v); };
  var setups = Array.isArray(r.setups) ? r.setups : null;
  var nSetups = setups ? setups.length : 0;
  var hasPlan = num(r.planPivot) && r.planPivot > 0;
  var adtv = num(r.adtvCr) ? r.adtvCr : null;
  var inZone = !!(r.fz && (r.fz.status || r.fz.members || r.fz.name));
  var catalyst = nSetups > 0 || r.thrust === true || r.ss === true || r.pp === true;
  var tier = "A", why = "no setup on this name";
  if (hasPlan && adtv !== null && adtv >= MERIT_LIQUID_CR) {
    tier = "D"; why = "plan + liquid enough to size (" + adtv.toFixed(0) + " Cr/day)";
  } else if (hasPlan && (nSetups > 0 || inZone)) {
    tier = "C"; why = hasPlan ? "has a plan and a setup" : "in the Focus Zone";
  } else if (inZone) {
    tier = "C"; why = "in the Focus Zone";
  } else if (catalyst) {
    tier = "B"; why = "a catalyst but no plan yet";
  }
  // The ceiling only guards the ONE case that would be dishonest: a tile that is
  // genuinely too small to host the content (size tier A, i.e. under 48x30). At
  // the real card size (B) a merit-earning tile DOES get its C/D content, because
  // the C/D items are a 14px ring and two 10px text lines - both of which fit in
  // 30px when they are the only extra (the style line sits over the strips, the
  // ring is absolutely positioned). Without this exception the size ladder would
  // cap the whole grid at B and merit could never apply - which is the bug this
  // function exists to fix (measured 2026-09-26: every tile B, C/D unreachable).
  if (cap < 1 && tier !== "A") {
    tier = "A";
    why = "tier capped by tile size (A)";
  }
  return withReason ? why : tier;
}
/** Build the 20-bar close sparkline path for a card tile (hero spec §2.2 tier B:
 *  "a 20-bar close sparkline (last 20 closes), y-scaled to those 20 closes").
 *
 *  Returns { points: [[x,y], ...], d: "x,y x,y ..." } ready for an inline SVG
 *  polyline. SVG, not canvas: 945 canvases is far too expensive, an SVG scales with
 *  the DPR for free, and the result is assertable in the DOM.
 *
 *  Rules that matter (each has a probe): y is scaled to THESE closes only, never to
 *  an absolute price; a flat series must not divide by zero; fewer than 20 closes
 *  produces fewer points and NEVER padded/invented ones (R3); a null series and a
 *  non-positive width return empty rather than throwing. */
function sparkPath(closes, width, height) {
  var out = { points: [], d: "" };
  var W = Number(width), H = Number(height);
  if (!Array.isArray(closes)) return out;
  var vals = [];
  for (var i = 0; i < closes.length; i++) {
    var v = closes[i];
    if (typeof v === "number" && isFinite(v)) vals.push(v);
  }
  if (vals.length < 2 || !(W > 0) || !(H > 0)) return out;
  var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
  var span = hi - lo;
  var n = vals.length;
  var pts = [];
  for (var k = 0; k < n; k++) {
    var x = (k / (n - 1)) * W;
    // A flat series (span === 0) would divide by zero; draw it mid-band instead.
    var y = span > 0 ? H - ((vals[k] - lo) / span) * H : H / 2;
    pts.push([Math.round(x * 100) / 100, Math.round(y * 100) / 100]);
  }
  var d = "";
  for (var j = 0; j < pts.length; j++) d += (j ? " " : "") + pts[j][0] + "," + pts[j][1];
  out.points = pts; out.d = d;
  return out;
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = { splitBands: splitBands, tierFor: tierFor, tierForCard: tierForCard,
                     meritTier: meritTier, sparkPath: sparkPath,
                     chipTileHeight: chipTileHeight, chipTileWidth: chipTileWidth,
                     STRATA_MIN_H: STRATA_MIN_H, BAND_RATIOS: BAND_RATIOS, TIER_MIN: TIER_MIN,
                     TIER_MIN_CARD: TIER_MIN_CARD, MERIT_LIQUID_CR: MERIT_LIQUID_CR };
}
// CARDS TILE GEOMETRY — CORE END

// TRACK-RECORD TAB (T3) — CORE START
const TRACK_HORIZONS = [1, 3, 5, 10, 21, 63];
// k -> setup family. The blob's own note fixes this order; tools/tracktab_test.cjs
// proves it per day against the day's `families` census (0 mismatches on the blob).
const TRACK_FAM_BY_K = ["EP", "IPO", "PULLBACK", "SQUEEZE"];
const TRACK_TIER_ORDER = ["published", "reconstructed-validated", "snapshot"];
const TRACK_TIER_LABEL = { "published": "published", "reconstructed-validated": "reconstructed", "snapshot": "snapshot" };
// Chip wording (the tier filter): All / Published / Reconstructed / Snapshots.
const TRACK_TIER_CHIP = { "published": "Published", "reconstructed-validated": "Reconstructed", "snapshot": "Snapshots" };

function trackEsc(s) {
  return String(s === null || s === undefined ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
// Signed percent from a stored fraction (0.0307 -> "+3.07%"). 0.0000 carries no sign.
function trackPct(v) {
  if (typeof v !== "number" || !isFinite(v)) return "—";
  const p = v * 100;
  return (p > 0 ? "+" : "") + p.toFixed(2) + "%";
}
function trackNum(n) {
  if (n === null || n === undefined || !isFinite(n)) return "—";
  return Number(n).toLocaleString("en-US");
}
function trackPx(v) {
  if (typeof v !== "number" || !isFinite(v)) return "—";
  return v.toFixed(2);
}
function trackSignClass(v) {
  if (typeof v !== "number" || !isFinite(v) || v === 0) return "tr-flat";
  return v > 0 ? "tr-pos" : "tr-neg";
}

// base64 -> bytes (atob is a browser + Node global; the harness runs this same path).
function trackB64Bytes(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

// The ONE decode path: DecompressionStream('gzip') -> text -> JSON.parse, timed.
// Every synchronous throw (bad base64, no stream support) is converted into a
// rejected promise, so the tab's fallback branch always sees a reason.
function trackDecodeBlob(b64) {
  if (typeof DecompressionStream !== "function" || typeof Response !== "function" || typeof Blob !== "function") {
    return Promise.reject(new Error("DecompressionStream unavailable in this browser"));
  }
  const now = () => (typeof performance !== "undefined" && performance.now) ? performance.now() : Date.now();
  let stream;
  try {
    const t0 = now();
    stream = new Blob([trackB64Bytes(b64)]).stream().pipeThrough(new DecompressionStream("gzip"));
    const t1 = now();
    return new Response(stream).text().then((txt) => {
      const t2 = now();
      const doc = JSON.parse(txt);
      const t3 = now();
      return { doc: doc, gunzipMs: Math.round(t1 - t0), parseMs: Math.round(t3 - t2) };
    });
  } catch (err) {
    return Promise.reject(err);
  }
}

// Decode ONCE per page: the promise and its result are cached for the session.
const TRACK_CACHE = { state: "idle", promise: null, doc: null, reason: "", gunzipMs: null, parseMs: null, decodes: 0 };
function trackDecodeOnce(b64) {
  if (TRACK_CACHE.promise) return TRACK_CACHE.promise;
  if (!b64 || typeof b64 !== "string") {
    TRACK_CACHE.state = "error";
    TRACK_CACHE.reason = "payload.trackRecordGz is absent";
    TRACK_CACHE.promise = Promise.resolve(null);
    return TRACK_CACHE.promise;
  }
  TRACK_CACHE.state = "decoding";
  TRACK_CACHE.decodes += 1;
  TRACK_CACHE.promise = trackDecodeBlob(b64).then((r) => {
    TRACK_CACHE.state = "ok";
    TRACK_CACHE.doc = r.doc;
    TRACK_CACHE.gunzipMs = r.gunzipMs;
    TRACK_CACHE.parseMs = r.parseMs;
    return r.doc;
  }).catch((err) => {
    TRACK_CACHE.state = "error";
    TRACK_CACHE.reason = (err && err.message) ? err.message : String(err);
    TRACK_CACHE.doc = null;
    return null;
  });
  return TRACK_CACHE.promise;
}

// A day as the tab needs it: date (the blob's `d`), tier, entry_format, counts and
// the day's own stored blocks. `raw` keeps the untouched day object for entry reads.
function trackDayMeta(day) {
  const entries = day.entries || [];
  const inferred = day.entry_format ? day.entry_format : ((entries.length && Array.isArray(entries[0])) ? "array-v3-trim" : "v1");
  return {
    raw: day, date: day.d, tier: day.tier || "snapshot", format: inferred,
    n: entries.length,
    families: day.families || null,
    pool: (day.pool === undefined ? null : day.pool),
    rows: (day.rows === undefined ? null : day.rows),
    nonEmptySetups: (day.non_empty_setups === undefined ? null : day.non_empty_setups),
    omissions: (day.omissions === undefined ? null : day.omissions),
    source: day.source || null, variant: day.variant || null,
    snapshotFile: day.snapshot_file || null,
    approximations: day.approximations || null,
    missingFields: day.missing_fields || null,
    uiGates: day.ui_gates_excluded || null,
    aggregates: day.aggregates || null
  };
}
// Newest first (the blob stores days oldest-first; the picker shows the newest on top).
function trackDays(doc) {
  const days = (doc && Array.isArray(doc.days)) ? doc.days : [];
  return days.map(trackDayMeta).sort((a, b) => (a.date < b.date ? 1 : (a.date > b.date ? -1 : 0)));
}
function trackTierCounts(days) {
  const out = {};
  for (const d of days) out[d.tier] = (out[d.tier] || 0) + 1;
  return out;
}

// One normalized row per stored entry. cells[i].open is the ONLY openness rule:
// array rows -> on < h ; v1 rows -> the stored `open` flag (identical to elapsed < h).
function trackRowFromArray(doc, e) {
  const on = e[11];
  const syms = (doc && doc.symbols) ? doc.symbols : [];
  const sym = syms[e[0]];
  return {
    symbol: (sym === undefined ? "#" + e[0] : sym),
    fam: TRACK_FAM_BY_K[e[1]] || "?",
    p0: e[2],
    cells: TRACK_HORIZONS.map((h, i) => ({ h: h, mv: e[3 + i], open: on < h, elapsed: on })),
    mfe: e[9], mae: e[10], on: on, basis: e[12] === 1
  };
}
// v1 rows: mv/open/elapsed read from the entry's own fwd block; mfe/mae/on are the
// widest-window extremes the packer derives (max mfe / min mae / max elapsed).
function trackRowFromV1(e) {
  const fwd = e.fwd || {};
  let mfe = null, mae = null, on = 0;
  const cells = TRACK_HORIZONS.map((h) => {
    const c = fwd[String(h)] || null;
    if (c) {
      if (typeof c.mfe === "number" && (mfe === null || c.mfe > mfe)) mfe = c.mfe;
      if (typeof c.mae === "number" && (mae === null || c.mae < mae)) mae = c.mae;
      if (typeof c.elapsed === "number" && c.elapsed > on) on = c.elapsed;
    }
    const elapsed = (c && typeof c.elapsed === "number") ? c.elapsed : null;
    return { h: h, mv: c ? c.mv : null, open: c ? (c.open === true || (elapsed !== null && elapsed < h)) : true, elapsed: elapsed };
  });
  if (on > 63) on = 63;
  return { symbol: e.s, fam: e.fam || "?", p0: e.p0, cells: cells, mfe: mfe, mae: mae, on: on, basis: null, rank: e.rank };
}
function trackRows(doc, meta) {
  const entries = (meta && meta.raw && meta.raw.entries) ? meta.raw.entries : [];
  if (meta && meta.format === "v1") return entries.map(trackRowFromV1);
  return entries.map((e) => trackRowFromArray(doc, e));
}

// Header line + freshness, derived from the blob's own tiers / counts / timestamps.
function trackHeaderLine(doc) {
  const t = (doc && doc.tiers) || {};
  const c = (doc && doc.counts) || {};
  const pub = t["published"] || 0, rec = t["reconstructed-validated"] || 0, snap = t["snapshot"] || 0;
  const entries = (c.entries === undefined || c.entries === null) ? null : c.entries;
  return "Published days: " + pub + " · reconstructed days: " + rec + " · saved snapshots: " + snap + " · entries: " + trackNum(entries);
}
function trackFreshnessLine(doc) {
  return "Data ends on " + ((doc && doc.session_end) || "—") + " · record made " + ((doc && doc.generated_at) || "—");
}

// Fallback when the blob cannot be decoded: the v1 published slice, labelled honestly.
function trackV1FallbackDays() {
  const tr = (typeof DATA !== "undefined" && DATA.trackRecord) ? DATA.trackRecord : {};
  const days = [];
  for (const d of (tr.days || [])) days.push(trackDayMeta(Object.assign({}, d, { tier: "published" })));
  for (const d of (tr.reconstructed_days || [])) days.push(trackDayMeta(Object.assign({}, d, { tier: "reconstructed-validated" })));
  return days.sort((a, b) => (a.date < b.date ? 1 : (a.date > b.date ? -1 : 0)));
}

// Aggregates exactly as stored: avg mv per family x horizon; n / median / % up /
// mfe / mae ride the cell title. A horizon with n = 0 prints "—", never a zero.
function trackAggCells(byFamily) {
  const rows = [];
  for (const k of TRACK_FAM_BY_K) {
    const blk = byFamily ? byFamily[k] : null;
    if (!blk) continue;
    const cells = TRACK_HORIZONS.map((h) => {
      const c = (blk.horizons || {})[String(h)] || null;
      if (!c || !c.n) return '<td class="tr-agg-c tr-flat" title="no closed window at ' + h + ' sessions">—</td>';
      const title = "h" + h + " · n " + trackNum(c.n) + " · avg " + trackPct(c.avg_mv) + " · median " + trackPct(c.med_mv)
        + " · " + (typeof c.pct_pos === "number" ? c.pct_pos.toFixed(2) + "% up" : "— up")
        + " · avg mfe " + trackPct(c.avg_mfe) + " · avg mae " + trackPct(c.avg_mae);
      return '<td class="tr-agg-c num ' + trackSignClass(c.avg_mv) + '" title="' + trackEsc(title) + '">' + trackPct(c.avg_mv) + '<span class="tr-agg-n">n ' + trackNum(c.n) + "</span></td>";
    }).join("");
    rows.push('<tr><th scope="row" class="tr-agg-fam">' + trackEsc(k) + '</th><td class="tr-agg-e num">' + trackNum(blk.entries) + "</td>" + cells + "</tr>");
  }
  return rows.join("");
}
function trackAggTableHtml(label, byFamily, note) {
  if (!byFamily) return "";
  const head = '<tr><th scope="col">family</th><th scope="col">entries</th>'
    + TRACK_HORIZONS.map((h) => '<th scope="col" title="average mv at ' + h + ' sessions (closed windows only)">h' + h + "</th>").join("") + "</tr>";
  return '<div class="tr-agg-block"><div class="tr-agg-label">' + trackEsc(label)
    + (note ? ' <span class="tr-meta">' + trackEsc(note) + "</span>" : "")
    + '</div><table class="tr-agg-table"><thead>' + head + "</thead><tbody>" + trackAggCells(byFamily) + "</tbody></table></div>";
}
// True iff at least one horizon cell, in any family, has a closed window (n > 0).
// A same-day-published set of entries has n = 0 everywhere (nothing has had time
// to close yet) — the table would render as entries-counts-plus-all-dashes, which
// reads as an empty block. That state gets a one-line explanation instead (below),
// never a table of nothing but dashes.
function trackAggHasClosedWindow(byFamily) {
  if (!byFamily) return false;
  for (const k of TRACK_FAM_BY_K) {
    const blk = byFamily[k];
    if (!blk || !blk.horizons) continue;
    for (const h of TRACK_HORIZONS) {
      const c = blk.horizons[String(h)];
      if (c && c.n) return true;
    }
  }
  return false;
}

// One row of the entries table. An open cell renders 'open' (with elapsed/needed and
// its to-date value in the title) and NEVER a zero; a ba = 1 row carries the chip.
function trackRowHtml(r) {
  const cells = r.cells.map((c) => {
    if (c.open) {
      const el = (c.elapsed === null || c.elapsed === undefined) ? "—" : c.elapsed;
      // to-date rides the title only once at least one session has actually elapsed:
      // a window that has not started has no observation, so it shows none.
      const obs = (typeof c.mv === "number" && typeof c.elapsed === "number" && c.elapsed >= 1) ? " · to-date " + trackPct(c.mv) : "";
      return '<td class="tr-c tr-open num" title="open · ' + el + " of " + c.h + " sessions elapsed" + trackEsc(obs) + '">open</td>';
    }
    return '<td class="tr-c num ' + trackSignClass(c.mv) + '">' + trackPct(c.mv) + "</td>";
  }).join("");
  let flags = "";
  if (r.basis === true) {
    const baTitle = "basis flagged: one single-session move above 35% sits inside the window this row was measured over (d+1 … d+" + r.on + ") — corporate-action suspicion. Flagged, never adjusted: the numbers stay as measured.";
    flags = '<span class="tr-flag-ba" title="' + trackEsc(baTitle) + '">basis flagged</span>';
  } else if (r.basis === null) {
    flags = '<span class="tr-flag-unknown" title="the v1 published slice carries no basis field — basis flags exist on snapshot-tier rows only">no basis field</span>';
  }
  const measured = (typeof r.on === "number") ? r.on : 0;
  return '<tr data-sym="' + trackEsc(r.symbol) + '">'
    + '<td class="tr-sym num"' + (r.rank ? ' title="rank ' + r.rank + '"' : "") + ">" + trackEsc(r.symbol) + "</td>"
    + '<td><span class="tr-fam tr-fam-' + trackEsc(r.fam) + '">' + trackEsc(r.fam) + "</span></td>"
    + '<td class="tr-c tr-p0 num">' + trackPx(r.p0) + "</td>" + cells
    + '<td class="tr-c num ' + trackSignClass(r.mfe) + '" title="widest-window maximum favourable excursion, % of p0 · ' + measured + ' sessions measured">' + trackPct(r.mfe) + "</td>"
    + '<td class="tr-c num ' + trackSignClass(r.mae) + '" title="widest-window maximum adverse excursion, % of p0 · ' + measured + ' sessions measured">' + trackPct(r.mae) + "</td>"
    + '<td class="tr-flags">' + flags + "</td></tr>";
}
const TRACK_CORE = {
  HORIZONS: TRACK_HORIZONS, FAM_BY_K: TRACK_FAM_BY_K, TIER_ORDER: TRACK_TIER_ORDER, TIER_LABEL: TRACK_TIER_LABEL, TIER_CHIP: TRACK_TIER_CHIP,
  cache: TRACK_CACHE, decodeBlob: trackDecodeBlob, decodeOnce: trackDecodeOnce,
  dayMeta: trackDayMeta, days: trackDays, tierCounts: trackTierCounts,
  rowFromArray: trackRowFromArray, rowFromV1: trackRowFromV1, rows: trackRows,
  headerLine: trackHeaderLine, freshnessLine: trackFreshnessLine, v1FallbackDays: trackV1FallbackDays,
  pct: trackPct, num: trackNum, px: trackPx, signClass: trackSignClass, esc: trackEsc,
  aggCells: trackAggCells, aggTableHtml: trackAggTableHtml, aggHasClosedWindow: trackAggHasClosedWindow, rowHtml: trackRowHtml
};
if (typeof window !== "undefined") window.TrackTabCore = TRACK_CORE;
if (typeof module !== "undefined" && module.exports) module.exports = TRACK_CORE;
// TRACK-RECORD TAB (T3) — CORE END

// TRACK-RECORD TAB (T3) — RENDERER START
const TRACK_UI = { key: "" };
// V3 language pass (CORRECTION_PATH_DESK_V2 Part G item 4, 2026-09-27): the
// day head shows only what a reader needs (date, tier, entries, families).
// Everything that names an internal storage detail — row-format label,
// source/variant, pool/snapshot-row counts, the snapshot file path, ui-gate
// reasons, and the v1 basis-field caveat — moves behind one collapsed
// "Technical details" disclosure so the visible screen never carries a
// developer string (audit 2026-09-27: these were the E_record dev-string hits).
function trackDayHeadHtml(meta, rows) {
  const bits = [];
  bits.push('<span class="tr-day-date">' + trackEsc(meta.date) + "</span>");
  bits.push('<span class="tr-tier-badge tr-tier-' + trackEsc(meta.tier) + '">' + trackEsc(TRACK_TIER_LABEL[meta.tier] || meta.tier) + "</span>");
  bits.push('<span class="tr-meta">' + trackNum(rows.length) + " entries</span>");
  if (meta.families) bits.push('<span class="tr-meta">' + TRACK_FAM_BY_K.map((k) => k + " " + trackNum(meta.families[k] || 0)).join(" · ") + "</span>");

  const tech = [];
  tech.push('<span class="tr-meta">stored row format: ' + trackEsc(meta.format === "v1" ? "older entry format (v1)" : "compact rows (entry_cols)") + "</span>");
  if (meta.source) tech.push('<span class="tr-meta">source: ' + trackEsc(meta.source) + "</span>");
  if (meta.variant) tech.push('<span class="tr-meta">variant: ' + trackEsc(meta.variant) + "</span>");
  if (meta.pool !== null) tech.push('<span class="tr-meta">pool ' + trackNum(meta.pool) + "</span>");
  if (meta.rows !== null) tech.push('<span class="tr-meta">snapshot rows ' + trackNum(meta.rows) + "</span>");
  if (meta.snapshotFile) tech.push('<span class="tr-meta">' + trackEsc(meta.snapshotFile) + "</span>");
  if (meta.uiGates && meta.uiGates.total) {
    const reasons = Object.keys(meta.uiGates.by_reason || {}).map((k) => k + " " + meta.uiGates.by_reason[k]).join(", ");
    tech.push('<span class="tr-meta" title="' + trackEsc(reasons) + '">not shown by screen rules: ' + trackNum(meta.uiGates.total) + "</span>");
  }
  if (meta.format === "v1") tech.push('<span class="tr-meta">These older entries use format v1. They do not include the basis field, so basis flags cannot be checked for these entries; flags are shown only for snapshot rows.</span>');
  if (meta.approximations && meta.approximations.length) tech.push('<span class="tr-meta">approximations declared in the record: ' + trackEsc(meta.approximations.join(", ")) + "</span>");
  if (meta.missingFields && meta.missingFields.length) tech.push('<span class="tr-meta">fields absent vs the live UI: ' + trackEsc(meta.missingFields.join(", ")) + "</span>");
  if (meta.omissions) tech.push('<span class="tr-meta">omissions: ' + trackEsc(String(meta.omissions)) + "</span>");

  return '<div class="tr-dayhead-row">' + bits.join("") + "</div>"
    + (tech.length ? '<details class="tr-tech-details"><summary>Technical details</summary><div class="tr-tech-body">' + tech.join("") + "</div></details>" : "");
}
function trackDayPanelHtml(doc, meta, rows, state) {
  const openCells = rows.reduce((a, r) => a + r.cells.filter((c) => c.open).length, 0);
  const totalCells = rows.length * TRACK_HORIZONS.length;
  const flagged = rows.filter((r) => r.basis === true).length;
  let html = '<div class="tr-count-line">'
    + '<span class="tr-meta">' + trackNum(rows.length) + " rows</span>"
    + '<span class="tr-meta">' + trackNum(openCells) + " of " + trackNum(totalCells) + " horizon cells still open</span>"
    + '<span class="tr-meta">' + (meta.format === "v1" ? "basis flags not carried on v1 rows" : trackNum(flagged) + " basis-flagged rows") + "</span>"
    + "</div>";
  const dayAgg = (meta.aggregates && meta.aggregates.by_family) ? meta.aggregates.by_family : null;
  if (dayAgg && trackAggHasClosedWindow(dayAgg)) {
    html += trackAggTableHtml("day aggregates — average return per family × horizon", dayAgg, "this day's entries only; hover a cell for n, median, % up, mfe, mae");
  } else if (dayAgg) {
    // real entries, but nothing has had time to close yet (a same-day-published set
    // of entries has n = 0 at every horizon) — say so, never render a wall of dashes.
    const nEntries = TRACK_FAM_BY_K.reduce((a, k) => a + ((dayAgg[k] && dayAgg[k].entries) || 0), 0);
    html += '<p class="tr-note">' + trackNum(nEntries) + ' entries logged this day; no horizon window has closed yet (forward returns need at least one session to elapse).</p>';
  } else {
    html += '<p class="tr-note">no aggregate block is stored on this day.</p>';
  }
  const tierBlk = (state === "ok" && doc && doc.aggregates_by_tier) ? doc.aggregates_by_tier[meta.tier] : null;
  if (tierBlk && tierBlk.by_family) {
    const nDays = (doc.tiers || {})[meta.tier] || 0;
    // V3 language pass: the summary itself is always-visible (a <details> never
    // hides its <summary>), so it stays plain language; the storage-internal
    // phrasing ("aggregates_by_tier[...]") moves into the title tooltip.
    html += '<details class="tr-agg-details"><summary title="' + trackEsc('aggregates_by_tier["' + meta.tier + '"], stored, not recomputed here')
      + '">' + trackEsc(TRACK_TIER_LABEL[meta.tier] || meta.tier) + " tier average — all " + trackNum(nDays) + " days on record</summary>"
      + trackAggTableHtml("tier block", tierBlk.by_family, "") + "</details>";
  }
  return html;
}
// FLAGS column: "no basis field" (or any other single value) repeated on every
// row is not information, it's noise — collapse it into one caption sentence
// instead (CORRECTION_PATH_DESK_V2 Part G item 4 / handoff §5.13). Returns the
// shared value when every row's flags state agrees, else null (column stays).
function trackFlagsSummary(rows) {
  if (!rows || !rows.length) return null;
  const kindOf = (r) => (r.basis === true ? "basis flagged" : (r.basis === null ? "no basis field" : "none"));
  const first = kindOf(rows[0]);
  for (let i = 1; i < rows.length; i++) if (kindOf(rows[i]) !== first) return null;
  return first;
}
// Idempotent inline styles for the track-record screen (this renderer may only
// touch ui/js/app.js's track-record region, never ui/css/app.css/shell.html) —
// the FLAGS-column collapse, the technical-details disclosure, and the stale
// banner all need small rules the shipped stylesheet doesn't carry yet.
function trackInjectStyles() {
  if (typeof document === "undefined" || !document.head || document.getElementById("tr-v2-fixes")) return;
  const style = document.createElement("style");
  style.id = "tr-v2-fixes";
  style.textContent = [
    "#tr-table.tr-flags-hidden th:last-child,#tr-table.tr-flags-hidden td:last-child{display:none;}",
    "#tr-table caption.tr-flags-caption{caption-side:bottom;text-align:left;font-size:11px;padding:6px 2px;}",
    ".tr-tech-details{margin-top:4px;}",
    ".tr-tech-details>summary{cursor:pointer;font-size:11px;color:#6B6558;}",
    ".tr-tech-body{display:flex;flex-wrap:wrap;gap:4px 10px;margin-top:3px;}",
    ".tr-stale-banner{display:flex;align-items:center;gap:8px;background:#FFFDF7;border:2px solid #955300;color:#955300;font-weight:700;padding:6px 10px;margin-bottom:8px;}",
    ".tr-stale-banner .tr-stale-label{text-transform:uppercase;font-size:11px;letter-spacing:0.04em;border:1px solid #955300;padding:1px 5px;}",
    // day-list buttons + tier chips: date/tier-badge/entries-count sat on one
    // line with no gap (audit 2026-09-27: "2026-09-22published209 entries" —
    // dead-looking because the whole row read as one run-on word) and the
    // "All 131" chip's label vs count badge touched with no gap either.
    ".tr-day{display:flex;flex-wrap:wrap;gap:2px 6px;align-items:baseline;}",
    ".tr-chip{display:inline-flex;align-items:center;gap:5px;}"
  ].join("\n");
  document.head.appendChild(style);
}
function renderTrackRecord() {
  const wrap = document.getElementById("trackwrap");
  if (!wrap) return;
  trackInjectStyles();
  const headEl = document.getElementById("tr-headline");
  const freshEl = document.getElementById("tr-fresh");
  const chipsEl = document.getElementById("tr-chips");
  const daysEl = document.getElementById("tr-days");
  const dayHeadEl = document.getElementById("tr-dayhead");
  const aggEl = document.getElementById("tr-agg");
  const tbodyEl = document.getElementById("tr-tbody");

  // The blob is decoded ONCE per page, on the first visit to the tab.
  if (TRACK_CACHE.state === "idle") {
    trackDecodeOnce(DATA.trackRecordGz).then(() => { if (STATE.view === "track") renderTrackRecord(); });
  }
  const state = TRACK_CACHE.state;
  const doc = TRACK_CACHE.doc;
  const days = (state === "ok" && doc) ? trackDays(doc) : (state === "error" ? trackV1FallbackDays() : []);
  const tier = STATE.trackTier || "all";
  const shown = (tier === "all") ? days : days.filter((d) => d.tier === tier);
  if (!shown.length || !shown.some((d) => d.date === STATE.trackDay)) STATE.trackDay = shown.length ? shown[0].date : null;
  const meta = shown.filter((d) => d.date === STATE.trackDay)[0] || null;
  const key = [state, TRACK_CACHE.decodes, TRACK_CACHE.reason, tier, STATE.trackDay, days.length, shown.length].join("|");
  wrap.dataset.trState = state;
  if (TRACK_UI.key === key) return;   // nothing changed: keep the DOM that is already built
  TRACK_UI.key = key;

  // S-68: the Record screen's inline Explain disclosure — the SAME assistant service
  // every other surface uses; reset to idle for the selected day (a context change
  // closes it; it never auto-opens). Optional by construction.
  try {
    if (window.SATMapsAssistant && typeof window.SATMapsAssistant.renderFor === "function") {
      window.SATMapsAssistant.renderFor("record", { day: STATE.trackDay || null,
        session: (typeof DATA !== "undefined" && DATA && DATA.session) ? DATA.session : null });
    }
  } catch (_) { /* the explain disclosure is never fatal */ }

  // Stale-record banner (CORRECTION_PATH_DESK_V2 Part G item 2 / handoff §5.2):
  // computed from fields the renderer already reads — doc.session_end (the
  // record's own last day) vs DATA.session (this build's session) — counted in
  // real trading sessions via the same DATA.sessionDates lookup the surveillance
  // chip already uses, never a calendar-day guess.
  let banner = document.getElementById("tr-stale-banner");
  const buildSession = (typeof DATA !== "undefined" && DATA && DATA.session) ? String(DATA.session) : null;
  const recordEnd = (state === "ok" && doc && doc.session_end) ? String(doc.session_end) : null;
  const behind = (recordEnd && buildSession && recordEnd !== buildSession && typeof surveillanceAgeSessions === "function")
    ? surveillanceAgeSessions(recordEnd, buildSession) : null;
  if (recordEnd && buildSession && recordEnd !== buildSession) {
    if (!banner) {
      banner = document.createElement("div");
      banner.id = "tr-stale-banner";
      banner.className = "tr-stale-banner";
      wrap.insertBefore(banner, wrap.firstChild);
    }
    const behindTxt = (behind === null) ? "" : " — " + behind + (behind === 1 ? " session" : " sessions") + " behind this build";
    banner.innerHTML = '<span class="tr-stale-label">Stale</span><span>Track record ends '
      + trackEsc(recordEnd) + trackEsc(behindTxt) + '. Run the nightly refresh.</span>';
    banner.style.display = "";
  } else if (banner) {
    banner.style.display = "none";
  }

  if (headEl) {
    const scoreLine = (DATA && DATA.callScore && DATA.callScore.line) ? DATA.callScore.line : "";
    if (state === "ok" && doc) headEl.textContent = (scoreLine ? scoreLine + " · " : "") + trackHeaderLine(doc);
    else if (state === "decoding") headEl.textContent = "Loading the full history…";
    else if (state === "error") {
      headEl.textContent = "Detailed history is unavailable; showing the published record instead.";
      headEl.title = TRACK_CACHE.reason || "The detailed history could not be read.";
    }
    else headEl.textContent = "—";
  }
  if (freshEl) {
    if (state === "ok" && doc) {
      // "decoded once in N ms (gunzip … + parse …)" was a visible dev string
      // (audit 2026-09-27) — it stays available, just as a tooltip, not on screen.
      freshEl.textContent = trackFreshnessLine(doc);
      freshEl.title = "decoded once in " + (TRACK_CACHE.gunzipMs + TRACK_CACHE.parseMs)
        + " ms (gunzip " + TRACK_CACHE.gunzipMs + " + parse " + TRACK_CACHE.parseMs + ")";
      freshEl.className = "tr-fresh";
    } else if (state === "error") {
      freshEl.textContent = "Published record shown: " + trackNum(days.length) + " days. Detailed snapshots are in a compressed file that could not be read.";
      freshEl.className = "tr-fresh tr-fresh-warn";
    } else {
      freshEl.textContent = "";
      freshEl.className = "tr-fresh";
    }
  }
  if (chipsEl) {
    const counts = trackTierCounts(days);
    const chip = (value, label, n) => '<button type="button" class="tr-chip' + (tier === value ? " on" : "") + '" data-tier="' + value + '" aria-pressed="' + (tier === value ? "true" : "false") + '">' + trackEsc(label) + ' <span class="tr-chip-n">' + trackNum(n) + "</span></button>";
    let html = chip("all", "All", days.length);
    for (const t of TRACK_TIER_ORDER) if (counts[t]) html += chip(t, TRACK_TIER_CHIP[t] || TRACK_TIER_LABEL[t], counts[t]);
    chipsEl.innerHTML = html;
    chipsEl.onclick = (ev) => {
      const btn = (ev.target && ev.target.closest) ? ev.target.closest("button[data-tier]") : null;
      if (!btn) return;
      STATE.trackTier = btn.dataset.tier;
      STATE.trackDay = null;
      renderTrackRecord();
    };
  }
  if (daysEl) {
    if (!shown.length) {
      daysEl.innerHTML = '<p class="tr-empty">' + (state === "decoding" ? "decoding the full history…" : "no days in this tier") + "</p>";
    } else {
      daysEl.innerHTML = shown.map((d) => {
        const sel = d.date === STATE.trackDay;
        const title = d.date + " · " + (TRACK_TIER_LABEL[d.tier] || d.tier) + " tier · " + d.n + " entries · " + (d.format === "v1" ? "v1 entry objects" : "array rows");
        return '<button type="button" class="tr-day' + (sel ? " on" : "") + '" data-day="' + trackEsc(d.date) + '" aria-pressed="' + (sel ? "true" : "false") + '" title="' + trackEsc(title) + '">'
          + '<span class="tr-day-d">' + trackEsc(d.date) + "</span>"
          + '<span class="tr-tier-badge tr-tier-' + trackEsc(d.tier) + '">' + trackEsc(TRACK_TIER_LABEL[d.tier] || d.tier) + "</span>"
          + '<span class="tr-day-n">' + trackNum(d.n) + " entries</span></button>";
      }).join("");
      daysEl.onclick = (ev) => {
        const btn = (ev.target && ev.target.closest) ? ev.target.closest("button[data-day]") : null;
        if (!btn) return;
        STATE.trackDay = btn.dataset.day;
        renderTrackRecord();
      };
    }
  }
  if (dayHeadEl && aggEl && tbodyEl) {
    if (!meta) {
      dayHeadEl.innerHTML = "";
      aggEl.innerHTML = state === "decoding"
        ? '<p class="tr-empty">decoding the full history… (one gunzip, then cached for the session)</p>'
        : '<p class="tr-empty">select a day</p>';
      tbodyEl.innerHTML = "";
    } else {
      const rows = trackRows(doc, meta);
      dayHeadEl.innerHTML = trackDayHeadHtml(meta, rows);
      aggEl.innerHTML = trackDayPanelHtml(doc, meta, rows, state);
      tbodyEl.innerHTML = rows.length
        ? rows.map(trackRowHtml).join("")
        : '<tr><td colspan="12" class="tr-empty">no entries recorded for this day — the snapshot setup pool was empty</td></tr>';
      // FLAGS column: hide it when every row says the same thing and state that
      // once in a caption instead (handoff §5.13 / CORRECTION_PATH Part G item 4).
      const tableEl = tbodyEl.parentNode;
      if (tableEl) {
        const uniform = trackFlagsSummary(rows);
        tableEl.classList.toggle("tr-flags-hidden", uniform !== null);
        let cap = tableEl.querySelector("caption.tr-flags-caption");
        if (uniform !== null) {
          if (!cap) {
            cap = document.createElement("caption");
            cap.className = "tr-flags-caption";
            tableEl.insertBefore(cap, tableEl.firstChild);
          }
          cap.textContent = "FLAGS: every row on this day is “" + uniform + "” — column hidden.";
        } else if (cap) {
          cap.remove();
        }
      }
    }
  }
  // §6.2 Record outcome beeswarm + calendar rail + family multiples (visual only)
  try { paintTrackOutcomeViz(doc, meta, state, shown); } catch (err) { try { console.warn("tr-bee", err); } catch (_) {} }
}

// §6.2 Record outcome beeswarm + calendar rail + family multiples
// Visual only; uses trackRecord entries' stored fwd returns as the beeswarm R-axis.
// True stop-distance R-multiples are NOT in the record — labelled honestly.

function trBeeReducedMotion() {
  try {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (_) { return false; }
}

function trBeeRFromRow(row, preferH) {
  // R-position = published forward return % of p0 at a closed horizon.
  // Prefer h=preferH (default 5, matches outcomes' 5-session stop window); else
  // the widest closed horizon. Open-only rows return null (drawn in the open tray).
  const cells = (row && row.cells) ? row.cells : [];
  const want = preferH || 5;
  let best = null;
  for (let i = 0; i < cells.length; i++) {
    const c = cells[i];
    if (!c || c.open || typeof c.mv !== "number" || !isFinite(c.mv)) continue;
    if (c.h === want) return { rPct: c.mv * 100, h: c.h, open: false, mv: c.mv };
    if (!best || c.h > best.h) best = { rPct: c.mv * 100, h: c.h, open: false, mv: c.mv };
  }
  return best;
}

function trBeeFamColor(fam) {
  const f = String(fam || "").toUpperCase();
  if (f === "EP") return "#0B3D91";       // electric blue (selection / EP)
  if (f === "IPO") return "#955300";      // warn / IPO
  if (f === "PULLBACK") return "#1F7A4C"; // up / pullback
  if (f === "SQUEEZE") return "#8B1E3F";  // accent
  return "#6B6558";
}

function trBeeEnsureHosts() {
  const wrap = document.getElementById("trackwrap");
  if (!wrap) return null;
  let viz = document.getElementById("tr-viz");
  if (!viz) {
    viz = document.createElement("div");
    viz.id = "tr-viz";
    viz.className = "tr-viz";
    viz.setAttribute("data-el", "tr-viz");
    viz.innerHTML = ""
      + '<div class="tr-cal-rail" id="tr-cal-rail" role="list" aria-label="Calendar rail of track-record days"></div>'
      + '<div class="tr-bee-head">'
      +   '<span class="tr-bee-title">Setup outcomes (one dot per setup)</span>'
      +   '<span class="tr-bee-axis" id="tr-bee-axis">Return (%) from entry price (p0) after 5 sessions (h5), once follow-up is complete</span>'
      + '</div>'
      + '<div class="tr-bee" id="tr-bee" data-el="tr-bee" role="img" aria-label="Setup outcomes; each dot is one setup"></div>'
      + '<div class="tr-bee-fams" id="tr-bee-fams" aria-label="Per-family outcome beeswarms"></div>'
      + '<p class="tr-bee-note" id="tr-bee-note"></p>';
    const chips = document.getElementById("tr-chips");
    const body = wrap.querySelector(".tr-body");
    if (chips && chips.parentNode) chips.parentNode.insertBefore(viz, chips.nextSibling);
    else if (body && body.parentNode) body.parentNode.insertBefore(viz, body);
    else wrap.appendChild(viz);
  }
  viz.hidden = false;
  return viz;
}

function trBeeCollectDots(doc, meta, state, shownDays) {
  // Selected day only when a day is chosen; otherwise all shown-tier days (capped).
  // Prefer closed-horizon rows, then published tier, so the CAP is not wasted on
  // open-only newest-day entries when falling back across the filter.
  const CAP = 500;
  const days = [];
  if (meta) days.push(meta);
  else if (Array.isArray(shownDays)) {
    for (let i = 0; i < shownDays.length; i++) days.push(shownDays[i]);
  }
  const closed = [];
  const open = [];
  let total = 0;
  for (let di = 0; di < days.length; di++) {
    const m = days[di];
    const rows = trackRows(doc, m);
    total += rows.length;
    for (let ri = 0; ri < rows.length; ri++) {
      const row = rows[ri];
      const rr = trBeeRFromRow(row, 5);
      const dot = {
        id: String(row.symbol || "") + "|" + String(row.fam || "") + "|" + String(m.date || ""),
        symbol: row.symbol,
        fam: row.fam || "?",
        date: m.date,
        rPct: rr ? rr.rPct : null,
        h: rr ? rr.h : null,
        openOnly: !rr,
        basis: row.basis === true,
        tier: m.tier || ""
      };
      if (rr) closed.push(dot); else open.push(dot);
    }
  }
  // Published closed first, then other closed, then open.
  const rank = (d) => (d.tier === "published" ? 0 : (d.tier === "reconstructed-validated" ? 1 : 2));
  closed.sort((a, b) => rank(a) - rank(b) || String(b.date).localeCompare(String(a.date)));
  const out = closed.concat(open).slice(0, CAP);
  return { dots: out, total: total, capped: total > CAP, cap: CAP };
}

function trBeePctile(vals, p) {
  if (!vals.length) return 0;
  const a = vals.slice().sort((x, y) => x - y);
  const i = Math.max(0, Math.min(a.length - 1, Math.round((p / 100) * (a.length - 1))));
  return a[i];
}

function trBeeLayout(dots, width, height) {
  // Horizontal beeswarm: X = R%, Y = vertical dodge within a single strip.
  const usable = dots.filter((d) => typeof d.rPct === "number" && isFinite(d.rPct));
  const openTray = dots.filter((d) => d.openOnly);
  const padL = 44, padR = 16, padT = 18, padB = 22;
  const plotW = Math.max(40, width - padL - padR);
  const plotH = Math.max(24, height - padT - padB);
  const vals = usable.map((d) => d.rPct);
  let lo = trBeePctile(vals, 2);
  let hi = trBeePctile(vals, 98);
  if (!(hi > lo)) { lo = -5; hi = 5; }
  // Keep 0 in view when the span crosses it.
  if (lo > 0) lo = Math.min(0, lo);
  if (hi < 0) hi = Math.max(0, hi);
  const span = hi - lo || 1;
  const xOf = (v) => padL + ((v - lo) / span) * plotW;
  const rDot = 4;
  // Sort by x then dodge in y
  const placed = usable.map((d) => ({
    d: d,
    x: xOf(Math.max(lo, Math.min(hi, d.rPct))),
    y: padT + plotH / 2,
    r: rDot
  })).sort((a, b) => a.x - b.x || String(a.d.symbol).localeCompare(String(b.d.symbol)));
  const gap = rDot * 2 + 1;
  for (let i = 0; i < placed.length; i++) {
    let y = padT + plotH / 2;
    let tries = 0;
    let dir = 1;
    while (tries < 40) {
      let hit = false;
      for (let j = 0; j < i; j++) {
        const dx = placed[i].x - placed[j].x;
        const dy = y - placed[j].y;
        if (dx * dx + dy * dy < gap * gap) { hit = true; break; }
      }
      if (!hit) break;
      tries += 1;
      y = padT + plotH / 2 + dir * Math.ceil(tries / 2) * (rDot + 0.5);
      if (y < padT + rDot) y = padT + rDot;
      if (y > padT + plotH - rDot) y = padT + plotH - rDot;
      dir = -dir;
    }
    placed[i].y = y;
  }
  return { placed: placed, openTray: openTray, lo: lo, hi: hi, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, plotH: plotH, xOf: xOf, width: width, height: height };
}

function trBeeFlip(host, nextHtml) {
  // FLIP without GSAP: remember first rects of .tr-bee-dot[data-id], swap HTML, invert, play.
  if (!host) return;
  const reduce = trBeeReducedMotion();
  const first = new Map();
  if (!reduce) {
    host.querySelectorAll(".tr-bee-dot[data-id]").forEach((el) => {
      try { first.set(el.getAttribute("data-id"), el.getBoundingClientRect()); } catch (_) {}
    });
  }
  host.innerHTML = nextHtml;
  if (reduce || !first.size) return;
  host.querySelectorAll(".tr-bee-dot[data-id]").forEach((el) => {
    const id = el.getAttribute("data-id");
    const f = first.get(id);
    if (!f) return;
    let l;
    try { l = el.getBoundingClientRect(); } catch (_) { return; }
    const dx = f.left - l.left;
    const dy = f.top - l.top;
    if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return;
    el.style.transform = "translate(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px)";
    el.style.transition = "none";
    requestAnimationFrame(() => {
      el.style.transition = "transform 220ms steps(5)";
      el.style.transform = "translate(0,0)";
    });
  });
}

function trBeeSvgHtml(layout, opts) {
  const o = opts || {};
  const w = layout.width, h = layout.height;
  const parts = [];
  parts.push('<svg class="tr-bee-svg" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" role="presentation">');
  // zero line
  const x0 = layout.xOf(0);
  if (x0 >= layout.padL && x0 <= layout.padL + layout.plotW) {
    parts.push('<line class="tr-bee-zero" x1="' + x0.toFixed(1) + '" y1="' + layout.padT + '" x2="' + x0.toFixed(1) + '" y2="' + (layout.padT + layout.plotH) + '" />');
  }
  // axis labels
  parts.push('<text class="tr-bee-lab" x="' + layout.padL + '" y="' + (h - 6) + '">' + layout.lo.toFixed(1) + '%</text>');
  parts.push('<text class="tr-bee-lab" x="' + (layout.padL + layout.plotW) + '" y="' + (h - 6) + '" text-anchor="end">' + layout.hi.toFixed(1) + '%</text>');
  parts.push('<text class="tr-bee-lab" x="' + (layout.padL + layout.plotW / 2) + '" y="' + (h - 6) + '" text-anchor="middle">0</text>');
  if (o.title) {
    parts.push('<text class="tr-bee-cap" x="' + layout.padL + '" y="12">' + trackEsc(o.title) + "</text>");
  }
  for (let i = 0; i < layout.placed.length; i++) {
    const p = layout.placed[i];
    const fill = trBeeFamColor(p.d.fam);
    const title = p.d.symbol + " · " + p.d.fam + " · " + (p.d.date || "") + " · " + p.d.h + "-session return " + (p.d.rPct >= 0 ? "+" : "") + p.d.rPct.toFixed(2) + "% from entry price (p0)";
    parts.push('<circle class="tr-bee-dot" data-id="' + trackEsc(p.d.id) + '" data-fam="' + trackEsc(p.d.fam) + '" cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="' + p.r + '" fill="' + fill + '"><title>' + trackEsc(title) + "</title></circle>");
  }
  parts.push("</svg>");
  if (layout.openTray.length) {
    parts.push('<div class="tr-bee-open">Follow-up still in progress: ' + trackNum(layout.openTray.length) + " setups</div>");
  }
  return parts.join("");
}

function trBeePaintCalendar(railEl, shown, selectedDate, dayStats) {
  if (!railEl) return;
  if (!shown || !shown.length) {
    railEl.innerHTML = '<span class="tr-cal-empty">no days</span>';
    return;
  }
  // Newest-first rail; cell size by n; colour by median closed h5 when known.
  let html = "";
  for (let i = 0; i < shown.length; i++) {
    const d = shown[i];
    const st = dayStats[d.date] || { med: null, n: d.n || 0 };
    const sel = d.date === selectedDate;
    let tone = "flat";
    if (typeof st.med === "number") tone = st.med > 0.15 ? "pos" : (st.med < -0.15 ? "neg" : "flat");
    const title = d.date + " · " + (TRACK_TIER_LABEL[d.tier] || d.tier) + " · " + trackNum(st.n) + " entries"
      + (typeof st.med === "number" ? (" · median return after 5 sessions " + trackPct(st.med / 100)) : " · no completed 5-session outcomes yet");
    // size by n (sqrt), clamped
    const sz = Math.max(10, Math.min(22, Math.round(8 + Math.sqrt(Math.max(0, st.n)) * 1.2)));
    html += '<button type="button" class="tr-cal-day tr-cal-' + tone + (sel ? " on" : "") + '" data-day="' + trackEsc(d.date) + '" title="' + trackEsc(title) + '" aria-pressed="' + (sel ? "true" : "false") + '" style="width:' + sz + 'px;height:' + sz + 'px"></button>';
  }
  railEl.innerHTML = html;
  railEl.onclick = (ev) => {
    const btn = (ev.target && ev.target.closest) ? ev.target.closest("button[data-day]") : null;
    if (!btn) return;
    STATE.trackDay = btn.dataset.day;
    renderTrackRecord();
  };
}

function trBeeDayStats(doc, shown) {
  const out = {};
  for (let i = 0; i < (shown || []).length; i++) {
    const m = shown[i];
    const rows = trackRows(doc, m);
    const vals = [];
    for (let r = 0; r < rows.length; r++) {
      const rr = trBeeRFromRow(rows[r], 5);
      if (rr) vals.push(rr.rPct);
    }
    vals.sort((a, b) => a - b);
    const med = vals.length ? vals[Math.floor(vals.length / 2)] : null;
    out[m.date] = { med: med, n: rows.length, closed: vals.length };
  }
  return out;
}

function paintTrackOutcomeViz(doc, meta, state, shown) {
  const viz = trBeeEnsureHosts();
  if (!viz) return;
  const bee = document.getElementById("tr-bee");
  const fams = document.getElementById("tr-bee-fams");
  const note = document.getElementById("tr-bee-note");
  const rail = document.getElementById("tr-cal-rail");
  const axis = document.getElementById("tr-bee-axis");

  if (state === "decoding") {
    if (bee) bee.innerHTML = '<p class="tr-empty">decoding the full history…</p>';
    if (fams) fams.innerHTML = "";
    if (note) note.textContent = "";
    if (rail) rail.innerHTML = "";
    return;
  }
  if (!shown || !shown.length) {
    if (bee) bee.innerHTML = '<p class="tr-empty">no days in this tier</p>';
    if (fams) fams.innerHTML = "";
    if (note) note.textContent = "";
    if (rail) rail.innerHTML = "";
    return;
  }

  const dayStats = trBeeDayStats(doc, shown);
  trBeePaintCalendar(rail, shown, STATE.trackDay, dayStats);

  // Prefer the selected day. If that day has no closed-horizon R yet (common on
  // the newest published day), fall back to all shown-tier days so the beeswarm
  // is not an empty open-tray — labelled honestly below.
  let pack = trBeeCollectDots(doc, meta, state, shown);
  let scope = meta ? ("day " + meta.date) : ("all " + shown.length + " days in filter");
  let fellBack = false;
  const closedN = pack.dots.filter((d) => !d.openOnly).length;
  if (meta && closedN === 0 && shown && shown.length > 1) {
    const pub = shown.filter((d) => d.tier === "published");
    const pool = pub.length ? pub : shown;
    pack = trBeeCollectDots(doc, null, state, pool);
    scope = (pub.length ? ("published days (" + pub.length + ")") : ("all " + shown.length + " days in filter"))
      + " (selected day has no completed 5-session follow-up yet)";
    fellBack = true;
  }
  const w = Math.max(320, Math.min(980, (bee && bee.clientWidth) ? bee.clientWidth : 720));
  const h = 168;
  const layout = trBeeLayout(pack.dots, w, h);
  const html = trBeeSvgHtml(layout, { title: scope + " · " + trackNum(layout.placed.length) + " closed dots" });
  trBeeFlip(bee, html);

  // Per-family small multiples
  if (fams) {
    let famHtml = "";
    for (let fi = 0; fi < TRACK_FAM_BY_K.length; fi++) {
      const fam = TRACK_FAM_BY_K[fi];
      const sub = pack.dots.filter((d) => d.fam === fam);
      const lw = 220, lh = 96;
      const lay = trBeeLayout(sub, lw, lh);
      famHtml += '<div class="tr-bee-fam" data-fam="' + trackEsc(fam) + '">';
      famHtml += trBeeSvgHtml(lay, { title: fam + " · n " + trackNum(sub.length) });
      famHtml += "</div>";
    }
    fams.innerHTML = famHtml;
  }

  if (axis) {
    axis.textContent = "Return after 5 sessions, measured from the entry price. Only completed periods are shown. R is unavailable because this record has no stop distance.";
  }
  if (note) {
    const bits = [];
    bits.push(trackNum(pack.dots.filter((d) => !d.openOnly).length) + " completed 5-session outcomes");
    bits.push(trackNum(pack.dots.filter((d) => d.openOnly).length) + " still awaiting 5-session follow-up");
    if (pack.capped) bits.push("capped at " + pack.cap + " of " + trackNum(pack.total) + " entries");
    if (fellBack) bits.push("selected day has no completed follow-up — showing completed calls across the filter");
    // Freshness / thin honesty
    const buildSession = (typeof DATA !== "undefined" && DATA && DATA.session) ? String(DATA.session) : null;
    const recordEnd = (state === "ok" && doc && doc.session_end) ? String(doc.session_end) : null;
    if (recordEnd && buildSession && recordEnd !== buildSession) {
      bits.push("record ends " + recordEnd + " (build session " + buildSession + ") — stale; rendered as published");
    } else if (shown.length <= 4) {
      bits.push("thin published slice (" + shown.length + " day" + (shown.length === 1 ? "" : "s") + ") — rendered honestly, no invented outcomes");
    }
    const oc = (typeof DATA !== "undefined" && DATA && DATA.outcomes) ? DATA.outcomes : null;
    if (oc && oc.displayText) bits.push("outcomes strip: " + oc.displayText);
    note.textContent = bits.join(" · ");
  }
}

// TRACK-RECORD TAB (T3) — RENDERER END

// ============================================================================
// P3-70 — `NEW LISTINGS`: the fresh-IPO VISUAL SCOUTING strip (replaces the
// IR2-UI diagnostic readout, owner review 2026-09-23 06:5x). Owner spec (plan
// 2026-09-23_004350 §P3-70): a no-ready headline + a QUIETER `Newly listed`
// strip below it, a `day N/15` badge (never an age progress bar), a large candle
// chart (≈ 1/3 of the row) with a visible pivot line, ONE reason on the surface
// (the trace in an expansion), motion only when a name CHANGES state, the
// coverage note ONCE for the section, and green/`Ready` UNAVAILABLE while the
// capacity rule is provisional (payload ipoRadar.readyEnabled false). Two
// SEPARATE LANES, never one mixed list — Mainboard is the default and SME is one
// click away with its own ranking and an unmistakable Watch-only label.
//
// The ONLY gate is payload.ipoRadar (frozen contract
// design/archive/market_map_check_20260921/ir2_contract_20260923.md §3.7):
// absent => render NOTHING at all (no shell, no placeholder, no console error).
//
// Number provenance (DESIGN_UPLIFT_V1 Part 0 R1/R5) — every number on screen and
// the ONE payload field behind it (the UI recomputes nothing):
//   `day N/15` badge      <- row.ageSessions ÷ ipoRadar.windowSessions
//   change % on the row   <- row.sinceFirstClosePct (since the listing-day close)
//   candle chart          <- row.microchart [[o,h,l,c]…]; [] prints a text line
//   pivot / stop lines    <- row.pattern.pivot / row.pattern.stop
//   contraction marks     <- row.evidence.contractionBars (last k bars underlined)
//   reason chips          <- row.evidence.rangeSeq · row.evidence.insideCount · row.pattern.pivot
//   lamp words / tone     <- row.stage · row.lamp (green unreachable while readyEnabled false)
//   headline              <- ipoRadar.audit.watch + audit.ready (a completed setup = a Watch row)
//   lane counts           <- ipoRadar.lanes.<lane>.count (ranked names; ≤3 rows rendered)
//   `Ready checks pending`<- ipoRadar.readyEnabled + ipoRadar.capacityRule.status
//   coverage note         <- ipoRadar.benchmark.nifty50 === null + benchmark.reason (ONCE)
//   provenance line       <- DATA.ipoIdentity.sourceFile / sourceUrl / sha256
//   expansion: why not Ready <- row.whyNotReady · rule trace <- row.stages[]
//   turnover calc <- row.observedTurnover3 + row.turnoverSource + row.tradeability.sessionsUsed
//   capacity line <- row.tradeability{shares,lots,capRs,capPct,pass} + row.evidence.capacity.binding
//   facts <- row.listed / row.identityState / row.issuePrice / row.listingDayClose /
//            row.lotSize + row.tradeability.lotSource / row.firstSeenAt / row.pattern.*
// The capacity line publishes the payload's OWN size block (tradeability.shares,
// the same field the plan cards read) — the strip never computes a size, never
// shows an R:R and never words an entry off a crossed level; an entry basis is
// printed only if a payload field carries one.
// Motion: ONE one-shot ring on a row whose stage+lamp CHANGED since this host's
// previous render (STATE.nl2Prev); zero animation frames under reduced motion.
// ============================================================================

function nlData() {
  try { return (typeof DATA !== "undefined" && DATA && DATA.ipoRadar) ? DATA.ipoRadar : null; } catch (_) { return null; }
}
function nlIsNum(v) { return typeof v === "number" && isFinite(v); }
function nlEsc(s) { return htmlEscape(s); }
function nlSlug(sym) { return String(sym || "x").replace(/[^A-Za-z0-9_-]/g, ""); }
function nlLaneKeys(d) {
  const lanes = (d && d.lanes) ? d.lanes : null;
  if (!lanes) return [];
  const out = [];
  const order = (d && Array.isArray(d.laneOrder)) ? d.laneOrder : [];
  order.concat(Object.keys(lanes)).forEach((k) => { if (lanes[k] && out.indexOf(k) < 0) out.push(k); });
  return out;
}
function nlActiveLane(d) {
  const keys = nlLaneKeys(d);
  if (!keys.length) return "";
  if (!STATE.nlLane || keys.indexOf(STATE.nlLane) < 0) STATE.nlLane = keys[0];
  return STATE.nlLane;
}
// R3: null is never zero — it prints `—` (or the contract's literal word) plus one
// of these reasons in words.
function nlNullReason(row, key) {
  if (row && row.mapped === false) return "No matching price series; nothing was measured.";
  if (key === "sinceFirstClosePct") return "No first closing price is in the saved data.";
  if (key === "vsNiftyPct") return "No Nifty 50 closing price is available for the same dates.";
  if (key === "turnover3dCr") return "Fewer than 3 trading sessions after listing.";
  if (key === "ageSessions") return "No listing date is in the identity file.";
  return "The source did not report this value.";
}
function nlPctText(v) { return (v > 0 ? "+" : (v < 0 ? "-" : "")) + Math.abs(v).toFixed(1) + "%"; }
// ── the surface's formatters (R5: the value comes from ONE payload field; these
//    only format it — nothing is re-measured, and null never becomes 0) ───────
function nl2Num(v) { return (v === null || v === undefined || !isFinite(Number(v))) ? null : Number(v); }
function nl2Rs(v) { const n = nl2Num(v); return n === null ? "—" : "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
function nl2Cr(v) { const n = nl2Num(v); return n === null ? "—" : "₹" + (n / 1e7).toFixed(2) + " Cr"; }
function nl2Int(v) { const n = nl2Num(v); return n === null ? "—" : Math.round(n).toLocaleString("en-IN"); }
function nl2Copy(k, extra) { try { return (typeof copyAttrs === "function") ? copyAttrs(k, extra) : ""; } catch (_) { return ""; } }
function nl2KV(k, v) { return '<span class="nl2-kv"><span class="nl-k">' + nlEsc(k) + '</span><span class="nl-v num">' + nlEsc(v) + "</span></span>"; }
// The lamp's words are the SCOUTING states only: FORMING · EXTENDED · UNSAFE ·
// CONFLICT (WATCH when a setup completes — Ready stays DISABLED this round).
// Green is UNREACHABLE while ipoRadar.readyEnabled is false: a green lamp in the
// payload reads `ready disabled`, never a green light. TEXT + marker, never
// colour alone. Tone <- row.lamp, words <- row.stage (one reader each).
const NL2_LAMP_TEXT = { "Watch": "WATCH", "Developing": "FORMING", "Discovered": "FORMING",
  "No controlled entry yet": "FORMING", "Extended": "EXTENDED", "Unsafe": "UNSAFE",
  "Invalidated": "UNSAFE", "Identity conflict": "CONFLICT" };
function nl2LampOf(row, d) {
  const raw = (row && typeof row.lamp === "string") ? row.lamp.toLowerCase() : "";
  const stage = (row && typeof row.stage === "string") ? row.stage : "";
  const enabled = !!(d && d.readyEnabled === true);
  if (raw === "green") {
    if (enabled) return { tone: "green", text: "READY", mark: "●", reason: null };
    return { tone: "none", text: "ready disabled", mark: "⊘", reason: "the payload cannot carry green while readyEnabled is false" };
  }
  const tone = (raw === "red") ? "red" : (raw === "amber") ? "amber" : "none";
  return {
    tone: tone,
    text: NL2_LAMP_TEXT[stage] || "FORMING",
    mark: tone === "red" ? "○" : (tone === "amber" ? "◐" : "⊘"),
    reason: raw ? null : "lamp not reported by the payload",
  };
}
// ── the large candle chart (≈ 1/3 of the row) ────────────────────────────────
// The SAME size floors as the card fix, read from their ONE home
// (window.SatMapsPartA.minCandlePaneH / minCandleBarW / miniChartMode — card.js).
// The mode is stamped on the canvas as data-mode, so a probe reads what was
// painted. Below EITHER floor the same bars draw as a close LINE with the SAME
// dashed pivot/stop lines. Bars come only from row.microchart: [] prints a text
// line — a candle is never fabricated.
function nl2Floors() {
  const p = (typeof window !== "undefined") ? window.SatMapsPartA : null;
  return (p && nlIsNum(p.minCandlePaneH) && nlIsNum(p.minCandleBarW) && typeof p.miniChartMode === "function")
    ? { h: p.minCandlePaneH, w: p.minCandleBarW, mode: p.miniChartMode } : null;
}
function nl2Bars(row) {
  const raw = (row && Array.isArray(row.microchart)) ? row.microchart : [];
  return raw.filter((b) => Array.isArray(b) && b.length >= 4 && [0, 1, 2, 3].every((i) => nlIsNum(Number(b[i]))))
    .map((b) => ({ o: Number(b[0]), h: Number(b[1]), l: Number(b[2]), c: Number(b[3]) }));
}
function nl2Ink(name, fallback) {
  try {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name);
    return (v && String(v).trim()) || fallback;
  } catch (_) { return fallback; }
}
function nl2ChartTitle(row, n, mode) {
  const pat = (row && row.pattern) ? row.pattern : {};
  const ev = (row && row.evidence) ? row.evidence : {};
  const bits = ["last " + n + " session(s) since listing", mode === "candle" ? "real candles" : "close line (below the candle-size floor)"];
  if (nlIsNum(pat.pivot)) bits.push("pivot " + nl2Rs(pat.pivot) + " dashed");
  if (nlIsNum(pat.stop)) bits.push("stop " + nl2Rs(pat.stop) + " dashed");
  if (nlIsNum(ev.contractionBars) && ev.contractionBars > 0) bits.push(ev.contractionBars + "-bar range contraction underlined");
  return bits.join(" · ");
}
function nl2ChartHtml(row) {
  const bars = nl2Bars(row);
  if (!bars.length) return '<span class="nl2-chart-none">no price data yet — nothing measured, nothing fabricated</span>';
  const floors = nl2Floors();
  if (!floors) return '<span class="nl2-chart-none">chart size floors unavailable (card.js not loaded)</span>';
  const h = 48;
  return '<div class="nl2-chartwrap"' + nl2Copy("nl2-chart", bars.length + " bars") + '>' +
    '<canvas class="nl2-cv" data-bars="' + bars.length + '" style="height:' + h + 'px;width:160px" role="img" aria-label="' + nlEsc(nl2ChartTitle(row, bars.length, "candle")) + '"></canvas>' +
  "</div>";
}
// The one paint pass: DPR-aware, never throws, never draws without a measured
// width (a hidden screen paints when it becomes visible — see the ResizeObserver
// in nl2PaintCharts). mode = the card's own miniChartMode(cssW, cssH, nBars).
function nl2PaintOne(cv, row, floors) {
  if (!cv || typeof cv.getContext !== "function" || !floors) return false;
  const bars = nl2Bars(row);
  if (!bars.length) return false;
  const cssH = 48;
  let cssW = 0;
  if (typeof cv.clientWidth === "number" && cv.clientWidth > 8) cssW = cv.clientWidth;
  else if (cv.parentNode && typeof cv.parentNode.clientWidth === "number" && cv.parentNode.clientWidth > 8) cssW = cv.parentNode.clientWidth;
  if (!cssW) return false;
  cssW = Math.max(160, Math.min(220, cssW));
  const mode = floors.mode(cssW, cssH, bars.length);
  const ctx = cv.getContext("2d");
  if (!ctx) return false;
  const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
  cv.width = Math.max(1, Math.round(cssW * dpr));
  cv.height = Math.max(1, Math.round(cssH * dpr));
  cv.style.height = cssH + "px";
  cv.setAttribute("data-mode", mode);
  if (ctx.setTransform) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);
  const pat = (row && row.pattern) ? row.pattern : {};
  const ev = (row && row.evidence) ? row.evidence : {};
  const pivot = nlIsNum(pat.pivot) ? pat.pivot : null;
  const stop = nlIsNum(pat.stop) ? pat.stop : null;
  const pad = 7;
  let lo = Infinity, hi = -Infinity;
  for (const b of bars) { if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; }
  if (pivot !== null) { lo = Math.min(lo, pivot); hi = Math.max(hi, pivot); }
  if (stop !== null) { lo = Math.min(lo, stop); hi = Math.max(hi, stop); }
  if (!isFinite(lo) || !isFinite(hi) || !(hi > lo)) { const mid = isFinite(lo) ? lo : 0; lo = mid - 0.5; hi = mid + 0.5; }
  const plot = Math.max(1, cssH - pad * 2);
  const n = bars.length;
  const slot = cssW / n;
  const yOf = (p) => pad + plot * (1 - (p - lo) / (hi - lo));
  const xOf = (i) => slot * (i + 0.5);
  const inkUp = nl2Ink("--positive", "#3fbf7f");
  const inkDn = nl2Ink("--negative", "#f0616d");
  const inkWick = nl2Ink("--ink-3", "#8b98a6");
  // 1 · the bars: real candles when the pane pays for them, else the close line
  if (mode === "candle") {
    const bw = Math.max(1.5, Math.min(slot * 0.62, Math.max(2, slot - 3)));
    bars.forEach((b, i) => {
      const cx = xOf(i);
      ctx.strokeStyle = inkWick;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(cx, yOf(b.h)); ctx.lineTo(cx, yOf(b.l)); ctx.stroke();
      const up = b.c >= b.o;
      const top = Math.min(yOf(b.o), yOf(b.c));
      const hgt = Math.max(1.5, Math.abs(yOf(b.c) - yOf(b.o)));
      ctx.fillStyle = up ? inkUp : inkDn;
      ctx.fillRect(cx - bw / 2, top, bw, hgt);
    });
  } else {
    const up = n > 1 ? bars[n - 1].c >= bars[0].c : true;
    const base = yOf(lo);
    ctx.beginPath(); ctx.moveTo(xOf(0), base);
    for (let i = 0; i < n; i++) ctx.lineTo(xOf(i), yOf(bars[i].c));
    ctx.lineTo(xOf(n - 1), base);
    ctx.closePath();
    ctx.fillStyle = up ? "rgba(63,191,127,0.07)" : "rgba(240,97,109,0.07)";
    ctx.fill();
    ctx.beginPath();
    for (let i = 0; i < n; i++) { const x = xOf(i), y = yOf(bars[i].c); if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); }
    ctx.strokeStyle = up ? inkUp : inkDn;
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
  // 2 · range-contraction marks: the last k bars' slots underlined, k =
  //     row.evidence.contractionBars (the payload's own count, clamped to the pane)
  const cb = nlIsNum(ev.contractionBars) ? Math.max(0, Math.min(n, Math.round(ev.contractionBars))) : 0;
  if (cb > 0) {
    const x0 = Math.max(1, xOf(n - cb) - slot * 0.5 + 2);
    const x1 = Math.min(cssW - 1, xOf(n - 1) + slot * 0.5 - 2);
    ctx.strokeStyle = nl2Ink("--ink-2", "#b4c0cc");
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(x0, cssH - 3); ctx.lineTo(x1, cssH - 3); ctx.stroke();
  }
  // 3 · the dashed price lines (the pivot line is REQUIRED on this surface; the
  //     stop joins it when the payload reports one) — dash 3/3, value on a plate,
  //     the chart workspace's own language.
  const priceLine = (text, y, ink, x) => {
    if (ctx.save) ctx.save();
    if (ctx.setLineDash) ctx.setLineDash([3, 3]);
    ctx.strokeStyle = ink;
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(cssW, y); ctx.stroke();
    if (ctx.setLineDash) ctx.setLineDash([]);
    ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    let tw = 0;
    try { tw = ctx.measureText ? ctx.measureText(text).width : String(text).length * 6; } catch (_) { tw = String(text).length * 6; }
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(x, y - 6.5, tw + 8, 13);
    ctx.fillStyle = ink;
    if (ctx.fillText) ctx.fillText(text, x + 4, y);
    if (ctx.restore) ctx.restore();
    return tw + 8;
  };
  if (pivot !== null) {
    const yP = Math.max(7, Math.min(cssH - 7, yOf(pivot)));
    priceLine("pivot " + nl2Rs(pivot), yP, nl2Ink("--accent", "#4cc2ff"), 2);
  }
  if (stop !== null) {
    const yS = Math.max(7, Math.min(cssH - 7, yOf(stop)));
    const collide = (pivot !== null) && Math.abs(Math.max(7, Math.min(cssH - 7, yOf(pivot))) - yS) < 13;
    priceLine("stop " + nl2Rs(stop), yS, nl2Ink("--negative", "#f0616d"), collide ? Math.max(2, cssW - 88) : 2);
  }
  cv.setAttribute("aria-label", nl2ChartTitle(row, n, mode));
  return true;
}
// ONE reason on the surface (the owner's sketch): the two check marks + the
// pivot — every word from a payload field. The verdict sentence, the near-miss
// clause and why-not-Ready live in the expansion, ONCE.
function nl2ReasonChips(row) {
  const ev = (row && row.evidence) ? row.evidence : {};
  const pat = (row && row.pattern) ? row.pattern : {};
  const out = [];
  const seq = (typeof ev.rangeSeq === "string" && ev.rangeSeq) ? ev.rangeSeq : null;
  if (seq === "shrinking") out.push({ cls: "nl2-pass", txt: "ranges contracting", mark: "✓" });
  else if (seq) out.push({ cls: "nl2-fail", txt: "ranges " + seq, mark: "✗" });
  else out.push({ cls: "nl2-miss", txt: "ranges unavailable", mark: "○" });
  if (nlIsNum(ev.insideCount)) {
    out.push(ev.insideCount >= 1
      ? { cls: "nl2-pass", txt: "inside bar", mark: "✓" }
      : { cls: "nl2-miss", txt: "inside bar missing", mark: "○" });
  } else out.push({ cls: "nl2-miss", txt: "inside bar unavailable", mark: "○" });
  if (nlIsNum(pat.pivot)) out.push({ cls: "nl2-pivot", txt: "pivot " + nl2Rs(pat.pivot), mark: "" });
  else out.push({ cls: "nl2-miss", txt: "pivot not set", mark: "○" });
  return out;
}
function nl2ReasonHtml(row) {
  const chips = nl2ReasonChips(row);
  return '<span class="nl2-reason"' + nl2Copy("nl2-reason", chips.map((c) => c.txt).join(" · ")) + ">" +
    chips.map((c) => '<span class="nl2-chip ' + c.cls + '">' + nlEsc(c.txt) + (c.mark ? " " + c.mark : "") + "</span>").join("") +
    "</span>";
}
// Motion ONLY when a name CHANGES state: tonight's stage|lamp for a symbol is
// compared with this host's previous render (STATE.nl2Prev); a change gets ONE
// one-shot ring on the lamp — no blinking, no moving bars. Under
// prefers-reduced-motion zero animation frames run and the state text is the
// only signal (the class is never added).
function nl2StateMotion(host) {
  if (!host) return 0;
  if (!STATE.nl2Prev) STATE.nl2Prev = {};
  let reduced = false;
  try { reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (_) { /* treated as motion allowed */ }
  let changed = 0;
  host.querySelectorAll(".nl2-row").forEach((rowEl) => {
    const sym = rowEl.getAttribute("data-sym");
    if (!sym) return;
    const lamp = rowEl.querySelector(".nl2-lamp");
    const txtEl = lamp ? lamp.querySelector(".nl2-lamp-text") : null;
    const key = lamp ? (String(lamp.getAttribute("data-lamp")) + "|" + String(txtEl ? txtEl.textContent : "")) : "";
    const prev = STATE.nl2Prev[sym];
    if (prev !== undefined && prev !== key) {
      changed++;
      if (!reduced) {
        rowEl.classList.add("nl2-changed");
        const done = () => rowEl.classList.remove("nl2-changed");
        rowEl.addEventListener("animationend", done, { once: true });
        setTimeout(done, 1200);
      }
    }
    STATE.nl2Prev[sym] = key;
  });
  return changed;
}
// One row of the scouting strip — the owner's sketch proportions: symbol · the
// `day N/15` badge · the change · the large candle chart (≈1/3 of the row) · the
// lamp. Below it ONE reason line + `View chart →`. The row surface toggles the
// expansion (the Focus-card disclosure pattern); the chart affordance opens the
// workspace on its own, so reading a row never hijacks a click.
function nl2RowHtml(row, laneKey, d, hostKey) {
  const sym = (row && row.symbol) ? String(row.symbol) : "—";
  const win = (d && nlIsNum(d.windowSessions)) ? d.windowSessions : null;
  const age = (row && nlIsNum(row.ageSessions)) ? row.ageSessions : null;
  const dayTxt = "day " + (age === null ? "—" : age) + "/" + (win === null ? "—" : win);
  const chgTxt = nlIsNum(row && row.sinceFirstClosePct) ? nlPctText(row.sinceFirstClosePct) : "—";
  const lamp = nl2LampOf(row, d);
  const uid = nlSlug(hostKey + "-" + laneKey + "-" + sym);
  const evId = "nl2-ev-" + uid;
  return '<div class="nl-row nl2-row" data-sym="' + nlEsc(sym) + '" data-lane="' + nlEsc(laneKey) + '">' +
    '<div class="nl2-sum" role="button" tabindex="0" aria-expanded="false" aria-controls="' + evId + '">' +
      '<div class="nl2-id">' +
        '<span class="nl2-sym">' + nlEsc(sym) + "</span>" +
        '<span class="nl2-day num"' + nl2Copy("nl2-day", dayTxt) + ">" + nlEsc(dayTxt) + "</span>" +
        '<span class="nl2-chg num"' + nl2Copy("nl2-chg", chgTxt) + ">" + nlEsc(chgTxt) + "</span>" +
      "</div>" +
      nl2ChartHtml(row) +
      '<div class="nl2-lamp" data-lamp="' + nlEsc(lamp.tone) + '"' + nl2Copy("nl2-lamp", lamp.text) + ">" +
        '<span class="nl2-lamp-mark" aria-hidden="true">' + lamp.mark + "</span>" +
        '<span class="nl2-lamp-text">' + nlEsc(lamp.text) + "</span>" +
        (lamp.reason ? '<span class="nl2-lamp-reason">' + nlEsc(lamp.reason) + "</span>" : "") +
      "</div>" +
    "</div>" +
    '<div class="nl2-r2">' +
      nl2ReasonHtml(row) +
      '<span class="nl2-view" role="button" tabindex="0"' + nl2Copy("nl2-view", sym) + ">View chart →</span>" +
    "</div>" +
    nl2EvidenceHtml(row, evId) +
  "</div>";
}
// The expansion (hidden until the row is opened): why not Ready ONCE (the
// payload's own sentence), the full rule trace (stages[] as rungs), the turnover
// calculation WITH its source (a proxy is flagged), the capacity line from the
// payload's own size block, and the identity facts — issue price and
// listing-day close are printed only when identityState is `verified`.
function nl2EvidenceHtml(row, evId) {
  const stages = (row && Array.isArray(row.stages)) ? row.stages : [];
  const tr = (row && row.tradeability) ? row.tradeability : {};
  const cap = (row && row.evidence && row.evidence.capacity) ? row.evidence.capacity : {};
  const pat = (row && row.pattern) ? row.pattern : {};
  const whyNot = (row && row.whyNotReady) ? String(row.whyNotReady) : null;
  const srcRaw = (row && typeof row.turnoverSource === "string") ? row.turnoverSource : null;
  const srcTxt = srcRaw === "exchange" ? "exchange-reported"
    : (srcRaw === "proxy" ? "Estimated value: close × shares traded; not reported by the exchange." : "Source not reported.");
  const ot = (row && nlIsNum(row.observedTurnover3)) ? Number(row.observedTurnover3) : null;
  const turnoverLine = (ot !== null)
    ? "observed turnover 3d ₹" + ot.toFixed(2) + " Cr · source " + srcTxt +
      (nlIsNum(tr.sessionsUsed) ? " · " + tr.sessionsUsed + " non-listing session(s) used" : "")
    : "no measured turnover — " + nlNullReason(row, "turnover3dCr");
  // The capacity line: the payload's own size block (tradeability.shares — the
  // same field the plan cards read). No size or ratio is recomputed here; the
  // strip shows no R:R and words no entry off a crossed level.
  const capLine = nlIsNum(tr.shares)
    ? "position " + nl2Int(tr.shares) + " share(s)" +
      (nlIsNum(tr.lots) ? " · " + nl2Int(tr.lots) + " lot(s)" : "") +
      (nlIsNum(tr.capRs) ? " · limit " + nl2Cr(tr.capRs) + " (" + (nlIsNum(tr.capPct) ? tr.capPct + "% of average daily traded value" : "limit percent not reported") + ")" : "") +
      (cap.binding ? " · binding " + String(cap.binding) : "") +
      (tr.pass === false ? " — over cap" : "")
    : "capacity not computed for this row";
  const rungs = stages.map((s) => {
    const pass = !!(s && s.pass);
    return '<li class="nl-rung ' + (pass ? "nl-pass" : "nl-fail") + '">' +
      '<span class="nl-rung-mark">' + (pass ? "✓ pass" : "✗ fail") + "</span>" +
      '<span class="nl-rung-name">' + nlEsc(s && s.name ? String(s.name) : "—") + "</span>" +
      '<span class="nl-rung-clause">' + nlEsc(s && s.clause ? String(s.clause) : "no clause reported") + "</span>" +
      '<span class="nl-rung-val num">' + nlEsc(s && s.value ? String(s.value) : "—") + "</span>" +
      "</li>";
  }).join("");
  const facts = [];
  if (row && row.listed) facts.push(nl2KV("listed", String(row.listed)));
  if (row && row.identityState) facts.push(nl2KV("identity", String(row.identityState)));
  if (row && row.identityState === "verified" && nlIsNum(row.issuePrice)) facts.push(nl2KV("issue price", nl2Rs(row.issuePrice)));
  if (row && row.identityState === "verified" && nlIsNum(row.listingDayClose)) facts.push(nl2KV("listing-day close", nl2Rs(row.listingDayClose)));
  if (row && row.identityState && row.identityState !== "verified") facts.push(nl2KV("issue price", "withheld — identity is " + String(row.identityState) + ", not verified"));
  if (row && nlIsNum(row.lotSize)) facts.push(nl2KV("lot size", nl2Int(row.lotSize) + (tr.lotSource ? " (" + String(tr.lotSource) + ")" : "")));
  else if (tr.lotSource) facts.push(nl2KV("lot size", "unknown (" + String(tr.lotSource) + ")"));
  if (row && row.firstSeenAt) facts.push(nl2KV("first seen", String(row.firstSeenAt)));
  if (pat.state) facts.push(nl2KV("pattern", String(pat.state) + (pat.nearMiss ? " (near miss)" : "")));
  if (pat.failedClause) facts.push(nl2KV("failed clause", String(pat.failedClause)));
  if (nlIsNum(pat.distancePct)) facts.push(nl2KV("distance to pivot", nlPctText(pat.distancePct) + (nlIsNum(pat.distanceRangeMult) ? " (" + pat.distanceRangeMult.toFixed(2) + "× the median daily range)" : "")));
  return '<div class="nl-evidence nl2-evidence" id="' + evId + '" hidden>' +
    '<div class="nl-ev-line nl-ev-block"><span class="nl-k">why not Ready</span>' +
      '<span class="nl-ev-blocking">' + (whyNot ? nlEsc(whyNot) : "— not included in the source data") + "</span></div>" +
    '<div class="nl-ev-line"><span class="nl-k">first blocking reason</span><span class="nl-v">' + nlEsc(row && row.blockingReason ? String(row.blockingReason) : "—") + "</span></div>" +
    (rungs ? '<ul class="nl-rungs">' + rungs + "</ul>" : '<div class="nl-ev-line nl-k">no funnel rungs reported for this row</div>') +
    '<div class="nl-ev-line"><span class="nl-k">turnover</span><span class="nl-v">' + nlEsc(turnoverLine) + "</span></div>" +
    '<div class="nl-ev-line"><span class="nl-k">capacity</span><span class="nl-v">' + nlEsc(capLine) + "</span></div>" +
    (cap.risk ? '<div class="nl-ev-line nl-k">' + nlEsc(String(cap.risk)) + "</div>" : "") +
    (facts.length ? '<div class="nl-ev-line nl-ev-facts">' + facts.join(" · ") + "</div>" : "") +
    '<div class="nl-ev-line nl-k">scouting evidence — not a plan, not an order</div>' +
  "</div>";
}
// One lane panel. Rows are capped at 3 per lane whatever lanes.<lane>.count says,
// and an empty lane says so in words instead of substituting another name. The
// SME lane carries its Watch-only banner (lot size and fill checks are not known
// for SME names — owner call 2026-09-23, DEC-005).
function nl2LanePanelHtml(key, lane, d, selected, hostKey) {
  const rows = (lane && Array.isArray(lane.rows)) ? lane.rows.slice(0, 3) : [];
  const label = (lane && lane.label) ? String(lane.label) : String(key);
  const note = (lane && lane.note) ? String(lane.note) : null;
  const smeBanner = (key === "sme")
    ? '<div class="nl2-smebanner"' + nl2Copy("nl2-sme") + ">SME lane — Watch-only: lot size and fill checks are not known for SME names, so no SME name can read Ready.</div>"
    : "";
  const body = rows.length
    ? rows.map((r) => nl2RowHtml(r, key, d, hostKey)).join("")
    : '<div class="nl-empty" data-nl-empty-lane="' + nlEsc(key) + '">no sound setup among fresh ' + nlEsc(label.toLowerCase()) + " listings yet</div>" +
      (note ? '<div class="nl2-lanenote">' + nlEsc(note) + "</div>" : "");
  return '<div class="nl-lane-panel nl2-panel" data-lane="' + nlEsc(key) + '" id="nl-panel-' + nlEsc(hostKey) + "-" + nlEsc(key) + '" role="tabpanel" aria-label="' + nlEsc(label) + ' lane"' + (selected ? "" : " hidden") + ">" + smeBanner + body + "</div>";
}
// The headline (P3-70 rule 1): `No fresh IPO ready to watch tonight.` when no
// fresh IPO has a completed setup (a Watch row — Ready stays disabled), then the
// QUIETER `Newly listed` strip below. Counts <- audit.watch + audit.ready.
function nl2HeadlineHtml(d) {
  const a = (d && d.audit) ? d.audit : {};
  const watch = nlIsNum(a.watch) ? a.watch : null;
  const ready = nlIsNum(a.ready) ? a.ready : null;
  const n = (watch === null || ready === null) ? null : (watch + ready);
  const txt = (n === null)
    ? "IPO readiness is not included in the source data"
    : (n >= 1
        ? (n + " fresh IPO" + (n === 1 ? "" : "s") + " ready to watch tonight.")
        : "No fresh IPO ready to watch tonight.");
  return '<div class="nl2-headline"' + nl2Copy("nl2-headline", (watch === null ? "watch —" : "watch " + watch) + " · ready " + (ready === null ? "—" : ready)) + ">" + nlEsc(txt) + "</div>";
}
function nl2FreshnessDisclosure(identity, buildSession) {
  if (!identity || typeof identity !== "object") return "Source identity details are unavailable. Download time was not recorded.";
  const validDate = (value) => {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
    const parsed = new Date(value + "T00:00:00Z");
    return !Number.isNaN(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value ? value : null;
  };
  const date = validDate(identity.sourceAsOf);
  const session = validDate(buildSession);
  const source = date ? "Identity source as of " + date : "Identity source date not reported";
  const status = identity.stale === true ? "marked stale" :
    (identity.stale === false ? "not marked stale" : "stale status not reported");
  const compared = identity.stale === true && session ? " for build session " + session :
    (session ? " for build session " + session : "");
  return source + "; " + status + compared + "; fetch time not recorded.";
}
function nl2StripHtml(d, hostKey) {
  const keys = nlLaneKeys(d);
  const active = nlActiveLane(d);
  const lanes = (d && d.lanes) ? d.lanes : {};
  const cr = (d && d.capacityRule) ? d.capacityRule : {};
  const tabs = keys.map((k) => {
    const lane = lanes[k] || {};
    const label = lane.label ? String(lane.label) : String(k);
    const count = nlIsNum(lane.count) ? String(lane.count) : "—";
    const sel = k === active;
    const wo = (k === "sme") ? '<span class="nl2-wo">Watch-only</span>' : "";
    return '<button type="button" class="nl-lane-btn" data-lane="' + nlEsc(k) + '" role="tab" aria-selected="' + (sel ? "true" : "false") +
      '" aria-controls="nl-panel-' + nlEsc(hostKey) + "-" + nlEsc(k) + '" title="' + nlEsc(label + " lane — its own ranking; never mixed with the other lane's rows") + '">' +
      nlEsc(label) + wo + ' <span class="nl-lane-n num">' + nlEsc(count) + "</span></button>";
  }).join('<span class="nl2-sep" aria-hidden="true">|</span>');
  // Fix (2026-09-26): the capacity-rule status, the Nifty-coverage note, the
  // snapshot provenance line and the "what this means" paragraph used to sit on
  // screen as permanent developer-facing text (raw payload reasons, field names).
  // None of it is a trading fact the strip needs visible by default, so it all
  // rides ONE title tooltip on the section header instead — nothing is dropped,
  // it just is not printed on the card.
  const bench = (d && d.benchmark) ? d.benchmark : {};
  const win = (d && nlIsNum(d.windowSessions)) ? String(d.windowSessions) : "—";
  const headTitleBits = [
    "Ready checks pending" + (cr.status ? " (" + String(cr.status) + ")" : "") +
      " — the capacity rule is provisional, so no fresh name can read Ready yet.",
  ];
  if (bench && bench.nifty50 === null) headTitleBits.push("Nifty 50 comparison unavailable — " + String(bench.reason || "reason not included in source data"));
  headTitleBits.push("Identity: " + nl2Identity());
  headTitleBits.push("Names in their first " + win + " sessions are discovered here and judged separately — a scouting strip, never a plan and never a buy signal.");
  const headTitle = headTitleBits.join(" · ");
  return '<div class="nl-head" title="' + nlEsc(headTitle) + '">' +
      '<span class="nl-title">NEW LISTINGS</span>' +
      '<div class="nl-lanes" role="tablist" aria-label="New listings lane (Mainboard and SME rank separately)">' + tabs + "</div>" +
    "</div>" +
    nl2HeadlineHtml(d) +
    '<div class="nl2-freshness" role="note">' + nlEsc(nl2FreshnessDisclosure(
      (typeof DATA !== "undefined" && DATA && DATA.ipoIdentity) ? DATA.ipoIdentity : null,
      (typeof DATA !== "undefined" && DATA) ? DATA.session : null)) + "</div>" +
    '<div class="nl2-sub">Newly listed</div>' +
    keys.map((k) => nl2LanePanelHtml(k, lanes[k], d, k === active, hostKey)).join("");
}
// The provenance line's title: the owner-supplied snapshot's own fields
// (sourceFile · sourceUrl · sha256). Never the words `provenance pending`.
function nl2Identity() {
  try {
    const I = (typeof DATA !== "undefined" && DATA && DATA.ipoIdentity) ? DATA.ipoIdentity : null;
    if (!I) return "source not reported by the payload";
    const bits = [];
    if (I.sourceFile) bits.push(String(I.sourceFile));
    if (I.sourceUrl) bits.push(String(I.sourceUrl));
    if (I.sha256) bits.push("sha256 " + String(I.sha256).slice(0, 16));
    return bits.length ? bits.join(" · ") : "source not reported by the payload";
  } catch (_) { return "source not reported by the payload"; }
}
function nlApplyLane(host) {
  const active = STATE.nlLane;
  host.querySelectorAll(".nl-lane-btn").forEach((b) => {
    b.setAttribute("aria-selected", b.getAttribute("data-lane") === active ? "true" : "false");
  });
  host.querySelectorAll(".nl-lane-panel").forEach((p) => {
    if (p.getAttribute("data-lane") === active) p.removeAttribute("hidden"); else p.setAttribute("hidden", "hidden");
  });
}
function nlToggleEvidence(rowEl) {
  const panel = rowEl.querySelector(".nl-evidence");
  const sum = rowEl.querySelector(".nl2-sum");
  if (!panel) return;
  const open = panel.hasAttribute("hidden");
  if (open) panel.removeAttribute("hidden"); else panel.setAttribute("hidden", "hidden");
  if (sum) sum.setAttribute("aria-expanded", open ? "true" : "false");
}
// The strip's one paint pass: every row's canvas is painted from its own
// row.microchart. A screen that is hidden at boot measures 0 and paints nothing;
// the ResizeObserver below repaints the moment the host gets a real width, so no
// canvas is ever left blank (and no candle is ever drawn from a guess).
let nl2LastData = null;
let nl2RO = null;
function nl2RowOf(d, laneKey, sym) {
  try {
    const lanes = (d && d.lanes) ? d.lanes : {};
    const rows = (lanes[laneKey] && Array.isArray(lanes[laneKey].rows)) ? lanes[laneKey].rows : [];
    for (const r of rows) { if (r && String(r.symbol) === String(sym)) return r; }
  } catch (_) { /* no data -> no paint */ }
  return null;
}
function nl2PaintCharts(host, d) {
  if (!host) return 0;
  const floors = nl2Floors();
  if (!floors) return 0;
  if (d) nl2LastData = d;
  let painted = 0;
  host.querySelectorAll(".nl2-row").forEach((rowEl) => {
    const row = nl2RowOf(nl2LastData, rowEl.getAttribute("data-lane"), rowEl.getAttribute("data-sym"));
    const cv = rowEl.querySelector("canvas.nl2-cv");
    if (!row || !cv) return;
    if (nl2PaintOne(cv, row, floors)) painted++;
    try {
      if (typeof ResizeObserver === "function") {
        if (!nl2RO) {
          nl2RO = new ResizeObserver((entries) => {
            entries.forEach((e) => {
              const el = e.target;
              if (!el || !el.querySelector) return;
              const c = el.querySelector("canvas.nl2-cv");
              const r2 = nl2RowOf(nl2LastData, el.getAttribute("data-lane"), el.getAttribute("data-sym"));
              if (c && r2) nl2PaintOne(c, r2, nl2Floors());
            });
          });
        }
        nl2RO.observe(rowEl);
      }
    } catch (_) { /* repaint-on-show is a nicety, never fatal */ }
  });
  return painted;
}
// Wiring: the lane tabs switch lanes (and repaint the newly shown panel's
// canvases); the row surface toggles the expansion; `View chart →` opens the
// chart workspace on its own so reading a row never hijacks the chart.
function nl2WireStrip(host) {
  if (!host) return;
  host.querySelectorAll(".nl-lane-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const k = btn.getAttribute("data-lane");
      if (!k) return;
      STATE.nlLane = k;
      nlApplyLane(host);
      nl2PaintCharts(host, null);
    });
  });
  host.querySelectorAll(".nl2-row").forEach((rowEl) => {
    const sym = rowEl.getAttribute("data-sym");
    const sum = rowEl.querySelector(".nl2-sum");
    const openEv = () => nlToggleEvidence(rowEl);
    if (sum) {
      sum.addEventListener("click", (ev) => {
        if (ev && ev.target && ev.target.closest && ev.target.closest(".nl2-view")) return; // the chart affordance owns that click
        openEv();
      });
      sum.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " " || ev.key === "Spacebar") { ev.preventDefault(); openEv(); }
      });
    }
    const view = rowEl.querySelector(".nl2-view");
    if (view) {
      const openChart = (ev) => {
        if (ev && ev.preventDefault) ev.preventDefault();
        if (ev && ev.stopPropagation) ev.stopPropagation();
        if (sym) { try { openChartWorkspace(sym); } catch (_) { /* the chart is never fatal */ } }
      };
      view.addEventListener("click", openChart);
      view.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " " || ev.key === "Spacebar") openChart(ev);
      });
    }
  });
}
function nlHostEl(id) {
  let host = document.getElementById(id);
  if (host) return host;
  const beginner = id === "nl-strip-s1";
  const anchorFz = document.getElementById(beginner ? "fz-zone-s1" : "fz-zone");
  const anchorSec = document.getElementById("radar-sections");
  const scope = (anchorFz && anchorFz.parentNode) || (anchorSec && anchorSec.parentNode) || document.getElementById(beginner ? "screen-s1" : "radarwrap");
  if (!scope) return null;
  host = document.createElement("div");
  host.className = "nl-strip";
  host.id = id;
  const anchor = anchorFz || (beginner ? null : anchorSec);
  if (anchor && anchor.parentNode === scope) scope.insertBefore(host, anchor);
  else scope.insertBefore(host, scope.firstChild);
  return host;
}
// The strip's only entry point. Renders the two lanes into the host that the shell
// (or the Tonight template) carries, or into the same position when a preview was
// built from an older artifact. Without payload.ipoRadar it renders nothing at all.
function renderNewListings(hostId) {
  const id = hostId || "nl-strip";
  const d = nlData();
  let host = document.getElementById(id);
  if (!d) {
    if (host) {
      host.innerHTML = "";
      host.hidden = true;
      if (host.parentNode) host.parentNode.removeChild(host);
    }
    return null;
  }
  host = host || nlHostEl(id);
  if (!host) return null;
  const hostKey = nlSlug(id.replace(/^nl-/, ""));
  host.hidden = false;
  host.innerHTML = nl2StripHtml(d, hostKey);
  nl2WireStrip(host);
  nl2PaintCharts(host, d);
  nl2StateMotion(host);
  return d;
}
if (typeof window !== "undefined") {
  window.SatMapsNewListings = { render: renderNewListings, data: nlData, lane: nlActiveLane, sheet: nl2StripHtml, paint: nl2PaintCharts, stateMotion: nl2StateMotion, lamps: nl2LampOf, floors: nl2Floors, chips: nl2ReasonChips, headline: nl2HeadlineHtml };
}

// Initialize live WebSocket client automatically
initLiveWebSocket();

// ── V1 Phase 7 (§7.2): the micro-physics layer ──────────────────────────────
// press (every button) · magnetic hover (primary buttons + view switcher) · card
// tilt (radar cards). One call, delegated on the document, so cards and buttons
// built later are covered too. wirePhysics() returns without binding anything
// under reduced motion — all three effects are off, with the capability kept.
try {
  if (window.SatMapsMotion && typeof window.SatMapsMotion.wirePhysics === "function") {
    window.SatMapsMotion.wirePhysics();
  }
} catch (e) { /* physics is never fatal */ }

// ── A.1 (hover micro-copy): wire the registry to the shell that is already on
// the page (the layer pills and the legends carry data-explain in the HTML), so
// every stamped element has a real aria-describedby target. Additive: it only
// appends the hidden describe nodes and never touches an interaction.
try { ensureExplainDefs(document); } catch (e) { /* copy is never fatal */ }
// A.1fix (2026-09-22): the surfaces the renders above never walk still hold tags
// at first paint — the themepills and the sector jump rail the build writes into
// the shell, the map legend's ·thin tag, and the workspace header's empty state
// inside the (closed) #chart-workspace dialog. ONE pass over the shell stamps
// them, so copy exists before any interaction; it only ever adds attributes.
try { applyExplain(document.body); } catch (e) { /* copy is never fatal */ }
try {
  window.SatMapsExplain = {
    registry: (COPY_LIB && COPY_LIB.terms) ? COPY_LIB.terms : {},
    lib: COPY_LIB,
    rules: EXPLAIN_RULES,
    keys: function () { return (COPY_LIB && COPY_LIB.keys) ? COPY_LIB.keys() : []; },
    explain: explain,
    explainAttrs: explainAttrs,
    explainMark: explainMark,
    applyExplain: applyExplain,
    ensureExplainDefs: ensureExplainDefs,
  };
} catch (e) { /* never fatal */ }

// Restore the saved route only after the full module has initialized. Explore
// renderers may read later top-level caches (notably Track's lexical cache/UI
// state); an earlier call can hit their temporal dead zone and leave a blank
// but otherwise correctly routed host.
try { renderBootScreen(); } catch (e) { /* the boot render is never fatal */ }
