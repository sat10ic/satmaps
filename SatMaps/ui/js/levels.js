// W15-D7 / Phase 2b: ONE trade-plan + position-size helper.
// Every plan surface (radar card, drawer, Band-3 sizing panel, chart price lines,
// beginner rows, workspace calculator) calls computeLevels(row, opts) — same stock,
// same numbers, everywhere. There is no second copy of this arithmetic anywhere.
//
// Shape + rules: design/BUILD_GUIDE_V1_REDESIGN_2026-09-22.md §2.2 / §2.3 and
// design/V1_MASTER_2026-09-22.md §2.4 (rulebook) / §2.5 (dynamic bands + risk
// profile) / §2.7 (grade, don't block). Fixtures: tools/test_levels.cjs.
//
// computeLevels(row, opts) -> exactly the guide §2.2 shape, or null when the row
// carries no plan (no planPivot/planStop and no manual pivot/stop) — a null is
// answered with a named reason on screen, never with an invented level.
//
//   {family, pattern, pivot, stop, target, riskPerShare, stopPct, stopAdr,
//    structStopPct, stopRoomAdr, distPct, distAdr, entryState, entryPrice,
//    shares, capital, riskRupees, binding, liqCapPct, liqCapRs, sharesLiq,
//    refuseReason, rr, stopBand, flags}
//
// `row` is either a payload row (planPivot/planStop/planTarget/planFamily/
// patternName/px/adr20/rvol20/listedSessions) or a manual plan object
// ({pivot, stop, target?, px?, adr20?}) as the S4 calculator and the workspace's
// custom entry/stop use. Manual plans never invent an entry state: without a px
// observation the plan stays at the trigger.
function computeLevels(row, opts) {
  "use strict";
  const o = opts || {};
  if (!row) return null;

  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;

  // ── the plan levels (builder §2.1 fields; manual objects as the fallback) ──
  let pivot = num(row.planPivot);
  let stop = num(row.planStop);
  let target = num(row.planTarget);
  let family = row.planFamily || null;
  let pattern = row.patternName || null;
  if (pivot === null || stop === null) {
    pivot = num(row.pivot);
    stop = num(row.stop);
    target = num(row.target);
    family = row.family || null;
    pattern = row.pattern || null;
  }
  if (pivot === null || stop === null || !(pivot > 0) || !(stop > 0) || !(stop < pivot)) return null;

  // ── settings: the row's plan is priced at the app's own capital/risk settings.
  // Manual plan objects ({pivot, stop, capital, riskPct, maxExpPct}) carry their
  // settings inline — that is the pre-2b call shape the S4 calculator, the
  // workspace calculator and the harnesses still use; payload rows do not have
  // these keys, so nothing can be shadowed by a row field.
  const state = (typeof STATE !== "undefined" && STATE) ? STATE : null;
  const profileName = o.riskProfile || row.riskProfile || (state && state.riskProfile) || "standard";
  const profile = RISK_PROFILES[profileName] || RISK_PROFILES.standard;
  // S-47 / DEC-069: an EXPLICIT caller key is authoritative — including when its
  // value is invalid. num() maps an invalid value to null, and an explicit null
  // REFUSES below (sizingError) instead of falling back; only a caller with NO
  // opinion (key absent) reads the row, then STATE. Before this, a surface that
  // parsed its own field to null (the chart workspace's calculator, a cleared
  // input) silently re-substituted the app's stored capital/risk/exposure — an
  // entered invalid value must withhold the size, never become another number.
  const pick = (key) => {
    if (Object.prototype.hasOwnProperty.call(o, key)) return num(o[key]);
    const fromRow = num(row[key]);
    if (fromRow !== null) return fromRow;
    return state ? num(state[key]) : null;
  };
  const capital = pick("capital");
  const riskPct = pick("riskPct");
  const maxExpPct = pick("maxExpPct");
  const sizingError = capital === null || !(capital > 0)
    ? "Capital is missing or not greater than 0 — position size withheld."
    : riskPct === null || riskPct < 0.1 || riskPct > 10
      ? "Risk % must be between 0.1 and 10 — position size withheld."
      : maxExpPct === null || maxExpPct < 5 || maxExpPct > 100
        ? "Max exposure % must be between 5 and 100 — position size withheld."
        : null;
  const regime = o.regime || (state && state.regime) || (typeof DATA !== "undefined" && DATA && DATA.regime ? DATA.regime.regime : null);

  // ── the ADR unit: adr20 is a percent of price (the post-fix convention) ────
  const adrPct = num(row.adr20) !== null ? num(row.adr20) : num(row.atrp20);
  const px = num(row.px);
  const rvol20 = num(row.rvol20);
  const listed = num(row.listedSessions);
  const setupAge = num(row.setupAge);

  const isIpo = listed !== null && listed <= IPO_SESSIONS;
  const isEpYoung = family === "EP" && setupAge !== null && setupAge >= 1 && setupAge <= EP_YOUNG_SESSIONS;
  const wideTolerance = isIpo || isEpYoung;

  // ── distance from price to trigger, signed: + means price must RISE ───────
  // Denominator = the price the trade would actually act from: the current price
  // while it is still below the trigger (the move still needed), the pivot once
  // price has passed it (the run is measured from the level). The guide's own
  // fixtures pin both bases (REFEX +1.30 = 3.80/293.20, CENTUM −6.50 =
  // −289.20/4450 with 1.65 ADR = 6.4989/3.94), so neither single base fits both.
  let distPct = null;
  let distAdr = null;
  let pastAdr = null;
  if (px !== null && px > 0) {
    const distBase = Math.min(px, pivot);
    distPct = ((pivot - px) / distBase) * 100;
    if (adrPct !== null && adrPct > 0) distAdr = distPct / adrPct;
    // "past the pivot" in ADR units — the §2.5 entry-state input
    pastAdr = (adrPct !== null && adrPct > 0) ? ((px - pivot) / pivot * 100) / adrPct : null;
  }

  // ── entry bands (§2.5): base bands, IPO/EP bands, then the shifts ─────────
  const bands = Object.assign({}, wideTolerance ? IPO_EP_BANDS : BASE_BANDS);
  const entryShift = (rvol20 !== null && rvol20 >= 3 ? 0.5 : 0)
    + (regime === "BULL" ? 0.5 : 0)
    - (regime === "BEAR" ? 0.5 : 0)
    + profile.entryShift;
  bands.at += entryShift;
  bands.extended += entryShift;
  bands.chase += entryShift;

  // F1: a price more than half a normal day under the pivot is not "at" the
  // trigger. The −0.5 cutoff is fixed; it does not move with the regime shift.
  // −0.5 ≤ pastAdr ≤ bands.at stays 'at'. Extended / chase / wait are unchanged.
  let entryState = "at";
  if (pastAdr !== null) {
    if (pastAdr < -0.5) entryState = "below";
    else if (pastAdr <= bands.at) entryState = "at";
    else if (pastAdr <= bands.extended) entryState = "extended";
    else if (pastAdr <= bands.chase) entryState = "chase";
    else entryState = "wait";
  }
  // entryPrice: the trigger when the plan is still ahead of price; the current
  // price when the plan is re-computed from market (§2.5); the trigger again when
  // the name is too extended to buy here — that is the level that re-arms it.
  // entryPrice: the trigger when the plan is still ahead of price; the close when
  // it has run past the entry band; and on a `wait` row (the trigger is crossed)
  // the UN-CROSSED re-arm level the plan publishes (planBuyLevel's own rule) —
  // never the dead pivot. P3-86 (orchestrator, 2026-09-23): WELINV's reward read
  // 9.4R off the crossed ₹2,230.70 while its published entry was the ₹2,413.70
  // re-arm (the honest reading ~1.0R); the entry basis now flows to the risk, the
  // size, the committed rupees, stopPct and the R:R through this ONE value.
  let entryPrice = (entryState === "extended" || entryState === "chase")
    ? (px !== null ? px : pivot)
    : pivot;
  let entryBasis = (entryState === "extended" || entryState === "chase") ? "close" : "trigger";
  // P3-86: the plan's OWN trigger reader decides (not the entry-state label alone) —
  // planBuyLevel reports `crossed` whenever tonight's close sits at or above the
  // pivot, so a boundary `at` row (px == pivot) is judged exactly like a `wait` row:
  // the entry is the un-crossed re-arm level, never the dead pivot. 5 plans tonight
  // (AAVAS, ASTEC, CTE, IKS, OPTIFIN) published entry == pivot this way.
  try {
    const bl = planBuyLevel(row, { px: px, pivot: pivot });
    if (bl && bl.crossed && !(entryState === "extended" || entryState === "chase")) {
      if (bl.kind === "re-arm" && typeof bl.level === "number" && isFinite(bl.level) && bl.level > stop) {
        entryPrice = bl.level;
        entryBasis = "re-arm";
      } else {
        entryPrice = (px !== null ? px : pivot);
        entryBasis = "close";
      }
    }
  } catch (_) { /* the trigger reader never fails the plan */ }

  // Entry style (HERO_MAP §4). Applied only when the caller names one, so every
  // existing fixture keeps today's entry. E2 sizes at the worst allowed fill.
  const requested = (o && o.entryStyle) || (row && row.entryStyle) || null;
  const entryStyle = (requested === "E1" || requested === "E2" || requested === "E3") ? requested : null;
  if (entryStyle === "E1" || entryStyle === "E3") {
    entryPrice = pivot;
    entryBasis = entryStyle === "E3" ? "retest" : "trigger";
  } else if (entryStyle === "E2" && adrPct !== null && adrPct > 0) {
    entryPrice = pivot * (1 + 0.5 * adrPct / 100);
    entryBasis = "e2-max";
  }
  const px2 = (n) => (typeof n === "number" && isFinite(n)) ? n.toFixed(2) : "—";
  const styleNote = entryStyle === "E2"
    ? `Plan level: strong close above ₹${px2(pivot)} (maximum ₹${px2(entryPrice)} = trigger + 0.5 ADR at ADR ${adrPct === null ? "—" : adrPct.toFixed(1)}%)`
    : entryStyle === "E3"
      /* V1-C (2026-10-07, amateur-comprehension pass): "retest" is trader shorthand and
         the line used to repeat it twice inside one middle-dot chain. The meaning is
         "place a limit order at this price and only buy if the price comes back to it".
         The price, the E3 code and the limit-order fact are all unchanged; levels.js:626
         still renders the short label "E3 retest entry (fixed buy price)" that
         tools/test_s46_copy_checkpoint.cjs pins. */
      ? `Buy level: ₹${px2(pivot)}. Buy only if the price comes back down to ₹${px2(pivot)}. Use a limit order at that price. (Plan style E3.)`
      : entryStyle === "E1"
        ? `Plan level: entry above the break at ₹${px2(pivot)}`
        : null;

  // ── risk, size and what actually binds (rupee risk stays at budget) ───────
  const riskPerShare = entryPrice - stop;
  const riskBudget = sizingError === null ? capital * (riskPct / 100) : 0;
  const sharesRisk = riskPerShare > 0 ? Math.floor(riskBudget / riskPerShare) : 0;
  const expCap = sizingError === null ? capital * (maxExpPct / 100) : 0;
  const sharesExposure = entryPrice > 0 ? Math.floor(expCap / entryPrice) : 0;

  // ── M3 (addendum §2): liquidity caps the SIZE, not just the words ─────────
  // The cap is a share of the 20-day ADTV: 1% standard, 2% aggressive
  // (Settings & Gates defaults — the owner may move them). The payload always
  // carries the adtvCr column, so a row that carries it with a null/zero value
  // is a row with no sizeable turnover: refuse, with the reason (HAVISHA, ADTV
  // ₹0L, was sized at 21,428 sh with no warning). Rows that do not carry the
  // column at all (legacy hand-built plan objects, the S4 calculator) are not
  // liquidity-capped — a missing field is not an observation.
  const adtvCr = num(row.adtvCr);
  const liqCarried = (row && typeof row === "object" && ("adtvCr" in row) && row.adtvCr !== undefined);
  const liqCapPct = profileName === "aggressive" ? 2 : 1;
  const liqCapRs = (adtvCr !== null && adtvCr > 0) ? adtvCr * 1e7 * liqCapPct / 100 : null;
  const sharesLiq = liqCapRs !== null ? Math.floor(liqCapRs / entryPrice) : null;
  const shares = (sharesLiq !== null)
    ? Math.min(Math.max(0, Math.min(sharesRisk, sharesExposure)), sharesLiq)
    : Math.max(0, Math.min(sharesRisk, sharesExposure));
  const committed = shares * entryPrice;
  const oneR = shares * riskPerShare;

  // ── stop geometry + stop bands (§2.5) ────────────────────────────────────
  // M1 (addendum §2): the stop is measured from the entry actually planned —
  // the trigger while the plan is still ahead of price, the current price when
  // the plan is re-planned from market. The old pivot-based reading understated
  // the band on every extended/chase row (DMCC: 4.89% → 11.61%, "1.1 ADR
  // normal" → 2.65 ADR wide). structStopPct keeps the pivot-based number, for
  // structure labels only.
  const stopPct = ((entryPrice - stop) / entryPrice) * 100;
  const structStopPct = ((pivot - stop) / pivot) * 100;
  const stopAdr = (adrPct !== null && adrPct > 0) ? stopPct / adrPct : null;
  // M2 (addendum §2): "stop room" is the SAME entry→stop reading as stopAdr —
  // one number, so the room meter and the band word can never contradict.
  const stopRoomAdr = stopAdr;
  const stopBands = wideTolerance ? IPO_EP_STOP_BANDS : BASE_STOP_BANDS;
  const normalMax = stopBands.normal + profile.stopShift;
  const wideEdge = stopBands.wide + profile.stopShift;

  const roundTripCost = COST_ROUND_TRIP * committed;
  const failsCostFloor = shares < 1
    || committed < MIN_POSITION_VALUE
    || (oneR > 0 && roundTripCost > COST_MAX_SHARE_OF_1R * oneR);
  const refusesWidth = stopPct > REFUSE_STOP_PCT;
  // M3 refusals: a carried-but-empty turnover column, or a cap that buys no share.
  const refusesTurnover = liqCarried && !(adtvCr !== null && adtvCr > 0);
  const refusesLiqCap = sharesLiq !== null && shares < 1;

  // ONE refusal kind per plan (the reason the card prints is derived from it).
  let refuseKind = null;
  if (sizingError !== null) refuseKind = "settings";
  else if (refusesWidth) refuseKind = "width";
  else if (refusesTurnover || refusesLiqCap) refuseKind = "illiquid";
  else if (shares < 1) refuseKind = "no-size";
  else if (failsCostFloor) refuseKind = "cost";

  let stopBand;
  if (refuseKind !== null) stopBand = "refuse";
  else if (stopAdr !== null && stopAdr <= normalMax) stopBand = "normal";
  else stopBand = "wide";   // graded, sized down, flagged — never hidden (§2.7 O1)

  // The refusal in words — one sentence, printed once on the plan line (§3.2).
  const refuseReason = refuseKind === null ? null
    : refuseKind === "settings" ? sizingError
    : refuseKind === "width" ? `stop is ${stopPct.toFixed(1)}% of price, above the ${REFUSE_STOP_PCT}% limit — plan refused`
    : refuseKind === "illiquid" ? (refusesTurnover
      ? "20-day traded value is missing — position size unavailable"
      : `${liqCapPct}% of 20-day average traded value (ADTV) buys less than one share — position size unavailable`)
    : refuseKind === "no-size" ? "the risk budget buys less than one share at this stop — no position size"
    : "round-trip costs exceed 25% of 1R, or position value is under ₹5,000 — plan refused";

  // binding = the argmin of the three caps (risk budget · exposure cap ·
  // liquidity cap); a size of 0 or a cost-floor failure reads as 'viability'.
  let binding = sharesExposure < sharesRisk ? "exposure" : "risk";
  if (sharesLiq !== null && sharesLiq < sharesRisk && sharesLiq <= sharesExposure) binding = "liquidity";
  if (shares < 1 || (failsCostFloor && !refusesWidth)) binding = "viability";

  // ── flags: machine-readable, one per graded condition ────────────────────
  const flags = [];
  if (stopBand === "wide") flags.push("wide-stop");
  if (stopBand === "wide" && stopAdr !== null && stopAdr > wideEdge) flags.push("stop-over-band");
  if (stopBand === "refuse") {
    flags.push(refuseKind === "settings" ? "refuse-sizing-input"
      : refuseKind === "width" ? "refuse-stop-too-wide"
      : refuseKind === "illiquid" ? "refuse-illiquid"
      : refuseKind === "no-size" ? "refuse-no-size" : "refuse-cost-viability");
  }
  if (entryState === "extended") flags.push("extended");
  if (entryState === "chase") flags.push("chase-zone");
  if (entryState === "wait") flags.push("wait-rearm");
  if (target === null) flags.push("no-target");
  if (isIpo) flags.push("ipo");
  if (isEpYoung) flags.push("young-ep");
  if (rvol20 !== null && rvol20 >= 3) flags.push("rvol-thrust");
  if (regime === "BULL") flags.push("regime-bull");
  else if (regime === "BEAR") flags.push("regime-bear");
  if (profileName === "aggressive") flags.push("aggressive");
  const hazards = Array.isArray(row.hazards) ? row.hazards : [];
  if (hazards.indexOf("T2T") >= 0) flags.push("t2t");
  if (row.deliveryConf === "DELIV-") flags.push("deliv-weak");
  if (row.circuit === "UC_RISK" || hazards.some((h) => /^CIRCUIT/.test(h))) flags.push("locked");
  if (family === "EP_AHEAD") flags.push("event-risk");

  // ── reward: honest R:R from the entry actually planned, null without a target
  const rr = (target !== null && entryPrice > stop) ? (target - entryPrice) / (entryPrice - stop) : null;

  return {
    family,
    pattern,
    pivot,
    stop,
    target,
    riskPerShare,
    stopPct,
    stopAdr,
    structStopPct,
    stopRoomAdr,
    distPct,
    distAdr,
    // P3-84 (owner review 2026-09-23): the observed close this plan was computed
    // against, carried on the plan so every target reader can judge the target
    // against TODAY's price (the old readers only knew entryPrice, which on a
    // `wait` row is the re-arm pivot — below the close — so a passed target
    // printed a positive R:R). null = no price observation.
    px,
    // P3-86: which level the entry (and therefore the risk, size, committed and
    // R:R) is measured from — "trigger" (un-crossed), "close" (extended/chase or a
    // crossed row with nothing un-crossed above), "re-arm" (the wait row's own
    // published level). Every reader that words the entry should use this.
    entryBasis,
    // P3-17 (A9): the "past the pivot" reading, exported as a returned field so the
    // trigger ladder never recomputes it (R5). Same number the §2.5 entry-state
    // decision above reads: ((px − pivot)/pivot × 100)/adr20, null without a price
    // or an ADR unit.
    pastAdr,
    entryState,
    entryPrice,
    entryStyle,
    styleNote,
    shares,
    capital: capital !== null ? capital : null,
    riskPct,
    maxExpPct,
    riskRupees: oneR,
    binding,
    liqCapPct,
    liqCapRs,
    sharesLiq,
    refuseReason,
    rr,
    stopBand,
    // P3-61 (addendum §2.3): the ladder's per-row fields, passed through from the
    // builder's payload — the CHOICE is the builder's (target_ladder in
    // build_theme_matrix.py), the READING is the UI's. A manual plan object
    // carries none of these and gets the neutral defaults.
    targetSource: (typeof row.targetSource === "string") ? row.targetSource : null,
    overheadR: (typeof row.overheadR === "number" && isFinite(row.overheadR)) ? row.overheadR : null,
    rrShortfall: row.rrShortfall === true,
    targetFlag: (typeof row.targetFlag === "string") ? row.targetFlag : null,
    targetReason: (typeof row.targetReason === "string") ? row.targetReason : null,
    minRR: (profile && typeof profile.minRR === "number") ? profile.minRR : null,
    flags,
  };
}

function planSizingInputsLine(levels) {
  if (!levels) return "Sizing inputs unavailable.";
  const amount = (value) => Number.isFinite(value)
    ? `₹${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}` : "unavailable";
  const percent = (value) => Number.isFinite(value) ? `${value}%` : "unavailable";
  const entryBasis = {
    trigger: "trigger", close: "current close", "re-arm": "re-arm level",
    "e2-max": "maximum permitted close", retest: "retest",
  }[levels.entryBasis] || "entry basis unavailable";
  return `Capital ${amount(levels.capital)} · Risk per trade ${percent(levels.riskPct)} · Maximum exposure ${percent(levels.maxExpPct)} · Entry basis: ${entryBasis} ${amount(levels.entryPrice)} · Plan stop ${amount(levels.stop)}`;
}

// ── band tables + settings (V1_MASTER §2.5) ─────────────────────────────────
const BASE_BANDS = { at: 0.5, extended: 1.5, chase: 3.0 };
const IPO_EP_BANDS = { at: 1.0, extended: 2.5, chase: 4.0 };
const BASE_STOP_BANDS = { normal: 2.5, wide: 4.0 };
const IPO_EP_STOP_BANDS = { normal: 3.5, wide: 5.0 };
const RISK_PROFILES = {
  // minRR (P3-61): the ladder's minimum acceptable reward-to-risk — the FIRST
  // candidate target that clears it wins. 1.5 standard / 2.0 aggressive; the
  // builder mirrors this table (build_theme_matrix.py MIN_RR) and
  // tools/test_levels.cjs asserts the two agree. Never hardcode 1.5 elsewhere.
  standard: { label: "standard", riskPctMax: 2, entryShift: 0, stopShift: 0, maxOpenRisk: 8, minRR: 1.5 },
  aggressive: { label: "aggressive", riskPctMax: 3, entryShift: 0.5, stopShift: 1, maxOpenRisk: 12, minRR: 2.0 },
};
const REFUSE_STOP_PCT = 25;            // §2.5 hard refusal ceiling
const COST_ROUND_TRIP = 0.0035;        // existing cost model (~0.35% incl STT/brokerage)
const COST_MAX_SHARE_OF_1R = 0.25;     // round-trip costs must stay under 25% of 1R
const MIN_POSITION_VALUE = 5000;       // cost-viability floor (₹)
const IPO_SESSIONS = 90;               // §2.5: IPO bands while listed ≤ 90 sessions
const EP_YOUNG_SESSIONS = 3;           // §2.5: EP day 1–3
const REVERSAL_FAMILIES = ["UNDERCUT_RALLY", "HVC_RECLAIM", "MA_RECLAIM"]; // §2.7 O5

// The ADR unit, defined once: ((pivot − stop) / pivot × 100) / adr20. computeLevels
// returns it as `stopAdr`; the card strip and the drawer print it (never rupees ÷ percent).
function planStopAdr(pivot, stop, adrPct) {
  if (!isFinite(pivot) || !isFinite(stop) || !isFinite(adrPct) || pivot <= 0 || adrPct <= 0) return null;
  return (((pivot - stop) / pivot) * 100) / adrPct;
}

// F1 bucket from the entry state alone. Liquidity, a refused stop and T2T are
// applied by the caller before this. 'below' is almost, never ready.
function defaultEntryStyle(regime) {
  if (regime === "BULL") return "E1";
  if (regime === "BEAR") return "E3";
  if (regime === "CHOP") return "E2";
  return null;
}
function resolveEntryStyle(row, regime) {
  const sym = row && row.s;
  try {
    const raw = localStorage.getItem("satmaps_entry_style");
    const map = raw ? JSON.parse(raw) : null;
    if (map && sym && (map[sym] === "E1" || map[sym] === "E2" || map[sym] === "E3")) return map[sym];
  } catch (_) { /* a missing store means the regime default */ }
  return defaultEntryStyle(regime);
}
function planTradeBucket(entryState) {
  if (entryState === "at" || entryState === "extended") return "ready";
  if (entryState === "below" || entryState === "wait") return "almost";
  return "hidden";
}

function planFamilyKind(family) {
  if (!family) return "unknown";
  if (REVERSAL_FAMILIES.indexOf(family) >= 0) return "reversal";
  if (family === "EP" || family === "EP_DELAYED" || family === "EP_AHEAD") return "event";
  return "continuation";
}

// Why a plan was refused — the words the card shows instead of a ✓ (§2.3).
// computeLevels' own refuseReason wins (it carries the M3 liquidity reasons);
// the flag mapping below is the fallback for hand-made plan objects.
function planRefusalReason(lv) {
  if (!lv) return "no plan for this row";
  if (typeof lv.refuseReason === "string" && lv.refuseReason) return lv.refuseReason;
  const has = (f) => Array.isArray(lv.flags) && lv.flags.indexOf(f) >= 0;
  if (has("refuse-illiquid")) return "20-day traded value is missing — position size unavailable";
  if (has("refuse-stop-too-wide")) {
    return `stop is ${lv.stopPct !== null ? lv.stopPct.toFixed(1) : "—"}% of price, above the ${REFUSE_STOP_PCT}% limit — plan refused`;
  }
  if (has("refuse-no-size")) return "the risk budget buys less than one share at this stop — no position size";
  if (has("refuse-cost-viability")) return "round-trip costs exceed 25% of 1R, or position value is under ₹5,000 — plan refused";
  return "plan refused because the stop is outside the allowed range";
}

// ── M5 (addendum §2): distances are stated in WORDS, never as signed numbers ─
// distPct keeps its internal sign (+ = price must rise); the UI never prints it
// — "−4.9% past trigger" reads as below to a trader, so the sign lives in the
// words: "4.9% above trigger" / "2.1% below trigger". ONE implementation, used
// by every surface that prints a distance (the card strip, the wait line, the
// entry flag).
function planDistanceWords(lv) {
  if (!lv || lv.distPct === null || lv.distPct === undefined || !isFinite(lv.distPct)) return "—";
  const above = lv.distPct < 0;   // negative = price is already above the trigger
  return `${Math.abs(lv.distPct).toFixed(1)}% ${above ? "above" : "below"} trigger`;
}

// The one place the ✓ / caution / refusal line is decided (§2.3, T4):
// the ✓ appears ONLY when the stop is inside the normal band and was tested.
function planStopBandCopy(lv) {
  if (!lv) return { tone: "unknown", text: "No plan; no stop check is available." };
  if (lv.stopBand === "refuse") return { tone: "refuse", text: `plan refused — ${planRefusalReason(lv)}` };
  if (lv.stopBand === "normal") return { tone: "ok", text: "✓ sized to risk — stop is within the usual range" };
  return { tone: "caution", text: "Stop is wide; position size is smaller." };
}

// Management line (§2.3): breakeven at +1R, then the 10 EMA (continuation
// families) or the higher lows (reversal families). No ADR arithmetic and no
// ADR-band wording — the concept is dead (banned by the guide §2.3).
function planManagementLine(lv) {
  if (!lv) return "Management: no plan — nothing to manage.";
  const oneR = (lv.entryPrice !== null && lv.entryPrice !== undefined && lv.riskPerShare !== null)
    ? lv.entryPrice + lv.riskPerShare : null;
  const kind = planFamilyKind(lv.family);
  const trail = kind === "reversal" ? "trail below each higher low" : "trail the 10-day exponential moving average (EMA)";
  return `Management: move the stop to breakeven after a +1R gain (one entry-to-stop risk unit)${oneR !== null ? ` (≥₹${oneR.toFixed(1)})` : ""}; then ${trail}.`;
}

// ── the passed-target rule (owner review 2026-09-23; P3-84 fix) ─────────────
// A target that sits BELOW the price the trade would act from has already been
// passed: the ratio it implies is negative, and a negative ratio printed as
// "+0.1R" is a lie about the trade (BLUESTONE: close ₹930.40, target ₹911.00,
// stop ₹798.20 → −0.15R). P3-84: the judgement is against TODAY's price (`px`),
// not only entryPrice — on a `wait` row entryPrice is the re-arm pivot, which
// sits BELOW the close, so a target the close already passed used to read
// "live" with a positive ratio (WELINV: close ₹2,408.90, target ₹2,340.60,
// entryPrice ₹2,230.70 → 2.57R published). ONE reader for every surface: the
// drawer's target box, the chart workspace's copied plan, the card's reward cell,
// the radar row and the Focus card all call this, so no surface can print a
// positive ratio on a target at or behind today's close.
function planTargetState(lv) {
  if (!lv) return { state: "none", rr: null, target: null };
  const target = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target) : null;
  if (target === null) return { state: "none", rr: null, target: null };
  const entry = (lv.entryPrice !== null && lv.entryPrice !== undefined && isFinite(lv.entryPrice) && lv.entryPrice > 0) ? Number(lv.entryPrice) : null;
  const px = (lv.px !== null && lv.px !== undefined && isFinite(lv.px) && lv.px > 0) ? Number(lv.px) : null;
  // P3-84: judged against the close FIRST — a target the close has reached is
  // passed whatever the entry price is.
  if (px !== null && target <= px) return { state: "passed", rr: null, target: target, entry: entry, px: px };
  if (entry === null) return { state: "unknown", rr: null, target: target, px: px };
  if (target < entry) return { state: "passed", rr: null, target: target, entry: entry, px: px };
  return { state: "live", rr: (lv.rr !== null && lv.rr !== undefined && isFinite(lv.rr)) ? Number(lv.rr) : null, target: target, entry: entry, px: px };
}
// The ONE sentence every surface prints for the target (the passed label is
// verbatim from the owner's review: `target already passed; R:R unavailable`).
function planTargetLine(lv) {
  const st = planTargetState(lv);
  if (st.state === "none") {
    // P3-61: the ladder's named-absence flag — no candidate above the entry.
    const flag = (lv && typeof lv.targetFlag === "string") ? lv.targetFlag : null;
    if (flag === "no-overhead") return "no target — no overhead level found above the entry";
    if (flag === "unadjusted") {
      return (lv && typeof lv.targetReason === "string" && lv.targetReason)
        ? lv.targetReason
        : "prior high looks unadjusted — no target";
    }
    return "no target — none published";
  }
  if (st.state === "passed") return `₹${st.target.toFixed(2)} — target already passed; reward-to-risk (R:R) unavailable`;
  if (st.state === "unknown") return `₹${st.target.toFixed(2)} — entry price unavailable; reward-to-risk (R:R) withheld`;
  const src = planTargetSourceWord(lv);
  const tgt = `₹${st.target.toFixed(2)}${src ? ` (${src})` : ""}`;
  return st.rr === null ? `${tgt} — reward-to-risk (R:R) unavailable` : `${tgt} (reward-to-risk (R:R) ${st.rr.toFixed(1)})`;
}
// P3-61: the builder's `targetSource` in words — `target ₹X (prior swing high)`.
function planTargetSourceWord(lv) {
  const s = (lv && typeof lv.targetSource === "string") ? lv.targetSource : null;
  if (s === "swing-high") return "prior swing high";
  if (s === "52w") return "52-week high";
  if (s === "measured") return "measured move";
  if (s === "adr-proj") return "ADR projection";
  return null;
}

// ── the crossed-trigger rule (P3-85, owner review 2026-09-23) ───────────────
// No surface may publish a buy level at or below tonight's close: a buy-stop
// below the market fills at the open (the FZ zone's own rule, applied payload-
// wide — the same rule card.js fzBuyLevel() runs for its three names). Below
// the trigger the published level is the trigger itself; once the close is
// above it, the un-crossed re-arm level is published — the row's own base high
// when it sits above the close, else today's high — and when neither does, no
// level exists and the state says so. ONE reader for the radar sentence, the
// stock card, the drawer and the copied plan.
function planPriceFmt(v) {
  const n = (typeof v === "number" && isFinite(v)) ? v : null;
  if (n === null) return "—";
  const s = n.toFixed(2);
  return s.replace(/\.?0+$/, "");
}
function planDayHigh(row) {
  const r = row || {};
  let bars = null;
  if (Array.isArray(r.candles) && r.candles.length) bars = r.candles;
  else {
    try { if (typeof getStockCandles === "function") bars = getStockCandles(r); } catch (_) { bars = null; }
  }
  if (!Array.isArray(bars) || !bars.length) return null;
  const last = bars[bars.length - 1];
  if (last === null || last === undefined) return null;
  if (Array.isArray(last)) return (typeof last[1] === "number" && isFinite(last[1])) ? last[1] : null;
  const h = (last.h !== undefined) ? last.h : last.high;
  return (typeof h === "number" && isFinite(h)) ? h : null;
}
function planBuyLevel(row, lv) {
  const r = row || {};
  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
  const px = (lv && num(lv.px) !== null) ? num(lv.px) : num(r.px);
  const pivot = (lv && num(lv.pivot) !== null) ? num(lv.pivot)
    : (num(r.planPivot) !== null ? num(r.planPivot) : num(r.pivot));
  if (pivot === null || !(pivot > 0)) return { level: null, kind: "none", crossed: false, text: "no trigger in this payload" };
  if (px === null || pivot > px) {
    return { level: pivot, kind: "trigger", crossed: false, why: "the trigger sits above tonight's close", text: `buy above ₹${planPriceFmt(pivot)}` };
  }
  const baseHi = num(r.baseHi);
  if (baseHi !== null && baseHi > px) {
    return { level: baseHi, kind: "re-arm", crossed: true, why: "the row's own base high",
      text: `trigger crossed today — re-arms above ₹${planPriceFmt(baseHi)}` };
  }
  const dayHi = planDayHigh(r);
  if (dayHi !== null && dayHi > px) {
    return { level: dayHi, kind: "re-arm", crossed: true, why: "today's high",
      text: `trigger crossed today — re-arms above ₹${planPriceFmt(dayHi)}` };
  }
  return { level: null, kind: "none", crossed: true, why: "nothing un-crossed sits above the close",
    text: `trigger crossed today — nothing un-crossed sits above the close ₹${planPriceFmt(px)}; wait for a pullback or a new base` };
}

// ── P3-61 §2.4 · the R-ladder — R multiples from entry and stop, always defined ─
// `1R ₹312  2R ₹336  3R ₹360    first overhead ₹318 (1.2R)` — shown on EVERY
// card with a plan, including when the target is null (the named target is a
// reference, not the promise). `overheadR` is the builder's distance to the
// FIRST resistance in R; when the payload does not carry it the segment says so
// (a blank always states its reason).
function planRLadder(lv) {
  if (!lv) return null;
  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
  const entry = num(lv.entryPrice);
  const risk = num(lv.riskPerShare);
  if (entry === null || risk === null || !(risk > 0)) return null;
  const ovR = num(lv.overheadR);
  return {
    entry: entry, risk: risk,
    r1: entry + risk, r2: entry + 2 * risk, r3: entry + 3 * risk,
    overheadR: ovR, overhead: (ovR !== null) ? entry + ovR * risk : null,
  };
}
function planLadderLine(lv) {
  const L = planRLadder(lv);
  if (!L) return "Risk levels (R ladder) unavailable. This plan has no entry or stop.";
  let t = `1R ₹${planPriceFmt(L.r1)}  2R ₹${planPriceFmt(L.r2)}  3R ₹${planPriceFmt(L.r3)}`;
  t += (L.overhead !== null)
    ? `    first overhead ₹${planPriceFmt(L.overhead)} (${L.overheadR.toFixed(1)}R)`
    : "    first overhead — not computed in this payload";
  return t;
}

// ── R14 (2026-09-26) · THE ENTRY TICK IS A BOUND, NOT A RECOMMENDATION ───────
// Master spec §5.5 / Wave 1: the R-ladder's entry tick must read as an explicit
// bound — the E2 MAXIMUM entry, the E3 limit — never a bare "entry" or a bare
// style token the owner could take as a price to buy. The wording lives HERE,
// next to the entry-style arithmetic that produces the number, so the rail's tick
// (ui/js/chart_tv.js rRailEntries) and the drawer's plan-levels panel can both
// label the same bound from ONE source instead of each inventing a phrase.
//
//   E1 → the trigger is a break level (buy-stop above it)
//   E2 → the pivot + 0.5 ADR is a CEILING: the worst fill the style allows
//   E3 → the pivot is a LIMIT: the only retest price the style buys
//
// The E2 ceiling uses the SAME expression computeLevels applies to entryPrice
// (pivot × (1 + 0.5 × adr% / 100)), so the bound can never be a different number
// from the plan. With no style named it falls back to the plan's own entryBasis
// and entryPrice — still a bound, still never a recommendation.
function planEntryBoundWord(lv, style) {
  const s = (style === "E1" || style === "E2" || style === "E3") ? style
    : ((lv && lv.entryStyle === "E1" || lv && lv.entryStyle === "E2" || lv && lv.entryStyle === "E3") ? lv.entryStyle : null);
  if (s === "E2") return "E2 max entry";
  if (s === "E3") return "E3 retest entry (fixed buy price)";
  if (s === "E1") return "E1 trigger entry";
  const b = (lv && typeof lv.entryBasis === "string") ? lv.entryBasis : null;
  if (b === "e2-max") return "E2 max entry";
  if (b === "retest") return "E3 retest entry (fixed buy price)";
  if (b === "re-arm") return "re-arm entry level";
  if (b === "close") return "entry at the close";
  return "entry level";
}
function planEntryBound(lv, style) {
  const L = planRLadder(lv);
  if (!L || !lv) return null;
  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
  const s = (style === "E1" || style === "E2" || style === "E3") ? style : null;
  // The word is decided by the SAME field computeLevels decided the entry with
  // (entryStyle, else entryBasis) — so a bound can never describe a different
  // entry than the plan actually planned.
  const basis = (typeof lv.entryBasis === "string") ? lv.entryBasis : null;
  const isE2 = (s === "E2") || (s === null && basis === "e2-max");
  const isE3 = (s === "E3") || (s === null && basis === "retest");
  // The PRICE is the plan's own entryPrice — never re-derived here. For E2 that
  // number IS pivot + 0.5 ADR (computeLevels' own arithmetic), so the ceiling
  // printed and the level planned are the same number by construction.
  let price = L.entry, ceiling = false, note = null;
  if (isE2) {
    price = num(lv.entryPrice) || L.entry;
    ceiling = true;
    // The plan's OWN sentence for this style (levels.js styleNote) is the note;
    // it carries the trigger and the ADR it was derived from. Absent → no note,
    // never an invented one.
    note = (typeof lv.styleNote === "string" && lv.styleNote) ? lv.styleNote : null;
  } else if (isE3) {
    if (num(lv.pivot) !== null) price = num(lv.pivot);
    note = (num(lv.pivot) !== null) ? `the retest of the pivot ₹${planPriceFmt(lv.pivot)}` : null;
  } else if (s === "E1" && num(lv.pivot) !== null) {
    price = num(lv.pivot);
    note = `the break above the pivot ₹${planPriceFmt(lv.pivot)}`;
  }
  const word = planEntryBoundWord(lv, s);
  const kind = ceiling
    ? "a CEILING — buy no higher than this; it is the worst fill the style allows, not a target"
    : (word.indexOf("E3 retest entry") === 0 ? "the fixed retest price in this style, not a target"
      : "the level this plan buys at, not a target");
  return {
    style: s, word: word, price: price, ceiling: ceiling,
    text: word + " ₹" + planPriceFmt(price) + " — " + kind + (note ? " (" + note + ")" : "") + ".",
  };
}
function planEntryBoundText(lv, style) {
  const b = planEntryBound(lv, style);
  return b ? b.text : "entry — no plan (this plan carries no entry and stop)";
}

window.computeLevels = computeLevels;
window.planTradeBucket = planTradeBucket;
window.defaultEntryStyle = defaultEntryStyle;
window.resolveEntryStyle = resolveEntryStyle;
window.planStopAdr = planStopAdr;
window.planDistanceWords = planDistanceWords;
window.planFamilyKind = planFamilyKind;
window.planRefusalReason = planRefusalReason;
window.planSizingInputsLine = planSizingInputsLine;
window.planStopBandCopy = planStopBandCopy;
window.planManagementLine = planManagementLine;
window.planTargetState = planTargetState;
window.planTargetLine = planTargetLine;
window.planTargetSourceWord = planTargetSourceWord;
window.planBuyLevel = planBuyLevel;
window.planRLadder = planRLadder;
window.planLadderLine = planLadderLine;
window.planEntryBoundWord = planEntryBoundWord;
window.planEntryBound = planEntryBound;
window.planEntryBoundText = planEntryBoundText;
window.planPriceFmt = planPriceFmt;
window.RISK_PROFILES = RISK_PROFILES;

// ── P3-17 (A9): the entry bands, exported ───────────────────────────────────
// The trigger ladder shades its zones from THESE edges — never hard-coded in the
// UI. `entryBands(row, opts)` applies exactly the shifts computeLevels applies
// (rVol thrust +0.5, BULL +0.5, BEAR −0.5, the risk profile's own shift), so the
// ladder's zone boundaries and the row's entry state can never disagree. A9 draws
// the bands for a NORMAL setup: pass a row without a rvol/IPO/EP reading and the
// options the ladder uses, and read `shift` to state the regime's effect.
function entryBands(row, opts) {
  const o = opts || {};
  const r = row || {};
  const state = (typeof STATE !== "undefined" && STATE) ? STATE : null;
  const profileName = o.riskProfile || (state && state.riskProfile) || "standard";
  const profile = RISK_PROFILES[profileName] || RISK_PROFILES.standard;
  const num = (v) => (typeof v === "number" && isFinite(v)) ? v : null;
  const listed = num(r.listedSessions);
  const isIpo = listed !== null && listed <= IPO_SESSIONS;
  const regime = o.regime || (state && state.regime) || (typeof DATA !== "undefined" && DATA && DATA.regime ? DATA.regime.regime : null);
  const rvol20 = num(o.rvol20 !== undefined ? o.rvol20 : r.rvol20);
  const shift = (rvol20 !== null && rvol20 >= 3 ? 0.5 : 0)
    + (regime === "BULL" ? 0.5 : 0)
    - (regime === "BEAR" ? 0.5 : 0)
    + profile.entryShift;
  const base = Object.assign({}, isIpo ? IPO_EP_BANDS : BASE_BANDS);
  return {
    regime, profile: profileName, isIpo,
    at: base.at + shift, extended: base.extended + shift, chase: base.chase + shift,
    shift, base: { at: base.at, extended: base.extended, chase: base.chase },
  };
}
window.entryBands = entryBands;
window.BASE_BANDS = BASE_BANDS;
window.IPO_EP_BANDS = IPO_EP_BANDS;
