/* ui/js/card.js — the V1 stock card: ONE component for the Pro radar and the
 * Beginner lists.
 *
 * Spec: design/BUILD_GUIDE_V1_REDESIGN_2026-09-22.md §3.1 (exact row order and
 * styles) and §3.2 (what to remove); design/V1_MASTER_2026-09-22.md §5.3 (merged
 * layout) and §5.4 (card rules).
 *
 *   renderStockCard(row, {mode, density, rank}) -> the card's nine rows as HTML
 *   makeStockCardEl(row, opts)                  -> those rows inside a real
 *                                                  element (.radar-card) for the
 *                                                  radar grid, actions wired
 *
 * Row order is FIXED (guide §3.1):
 *   1 header    rank (position in THIS list, zero-padded) · symbol · price ·
 *               day change ▲/▼ · L T B E lights · at most 2 badges
 *   2 context   industry · theme rank + arrow · patternName (11px, one line)
 *   3 catalyst  catalyst status + delivery flag — only when present
 *   4 chart     40 real candles (getStockCandles), dashed trigger (accent) and
 *               dashed stop (negative), canvas 100% width × 64px, DPR-scaled
 *   5 geometry  bar stop→pivot + price marker · left: distPct/distAdr with ONE
 *               sign convention (+ = price must rise) · right: stop x.x ADR +
 *               the stop band word from the plan
 *   6 consequence  the money at stake — the ONLY place "risk"/stopped money shows
 *   7 why size  "Why N sh: <binding in words>"
 *   8 meters    stop room (4 bands) · cleanliness · liquidity · Q score @n/8
 *   9 actions   Watch · Act · Skip · expand chart (28px high)
 *
 * Everything the card cannot draw from real inputs is named, never invented:
 * a blank is always "—" plus the reason, and a withheld plan is one line
 * carrying planRefusalReason()/planNote (guide §3.2).
 *
 * This file is registered in the scripts_bundle (build_theme_matrix.py) and is
 * inlined BEFORE app.js, so it only defines functions at load time; the app's
 * helpers (computeLevels, htmlEscape, formatRupees, fmtAdtv, getStockCandles,
 * primaryStage, STATE, DATA …) are read at call time and are guarded, so the
 * card also runs inside the Node harnesses with stubs.
 */

// ---------------------------------------------------------------- shared reads
// STATE/DATA are app.js top-level consts (global lexical scope) — guarded here
// because this file is evaluated before app.js.
function scState() {
  try { if (typeof STATE !== "undefined" && STATE) return STATE; } catch (_) { /* TDZ */ }
  try { return (typeof window !== "undefined" && window.STATE) ? window.STATE : {}; } catch (_) { return {}; }
}
function scEsc(str) {
  try { if (typeof htmlEscape === "function") return htmlEscape(str); } catch (_) { /* not loaded yet */ }
  return (!str) ? "" : String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function scRupees(val) {
  try { if (typeof formatRupees === "function") return formatRupees(val); } catch (_) { /* not loaded yet */ }
  if (val === null || val === undefined || isNaN(val)) return "—";
  if (val >= 10000000) return "₹" + (val / 10000000).toFixed(2) + "Cr";
  if (val >= 100000) return "₹" + (val / 100000).toFixed(1) + "L";
  if (val >= 1000) return "₹" + (val / 1000).toFixed(1) + "k";
  return "₹" + Math.round(val);
}
function scAdtv(v) {
  try { if (typeof fmtAdtv === "function") return fmtAdtv(v); } catch (_) { /* not loaded yet */ }
  return (v === null || v === undefined || !isFinite(v)) ? "—" : (v < 0.1 ? `₹${(v * 100).toFixed(0)}L` : `₹${v.toFixed(1)}Cr`);
}
function scNum(v) { return (v === null || v === undefined || !isFinite(v)) ? null : Number(v); }
// The card's own plan read — same helper every other surface uses (§2.2).
function scLevels(row) {
  try {
    if (typeof computeLevels !== "function") return null;
    const s = scState();
    let regime = s.regime;
    try { if (!regime && typeof DATA !== "undefined" && DATA && DATA.regime) regime = DATA.regime.regime; } catch (_) {}
    const style = (typeof resolveEntryStyle === "function") ? resolveEntryStyle(row, regime) : null;
    return computeLevels(row, { capital: s.capital, riskPct: s.riskPct, maxExpPct: s.maxExpPct, entryStyle: style });
  } catch (_) { return null; }
}
function scMode(opts) {
  const o = opts || {};
  if (o.mode) return o.mode === "beginner" ? "beginner" : "pro";
  const s = scState();
  return (s.mode === "beginner") ? "beginner" : "pro";
}
// Words, not numbers, for the Beginner voice (guide §3.1: same function, same
// layout; only the voice changes).
const SC_IS_BEGINNER = (mode) => mode === "beginner";
// F6: Keep internal setup tokens out of visible copy and title tooltips.
function scWordsScrub(text) {
  return String(text || "")
    .replace(/\bRS63\b/g, "3-month strength")
    .replace(/\brVol\b/g, "volume vs normal")
    .replace(/\bADTV\b/g, "traded per day")
    .replace(/\bHVC\b/g, "big-volume day")
    .replace(/\bAVWAP\b/g, "average buyer's price")
    .replace(/\bT2T\b/g, "trade-for-trade")
    .replace(/\bACCEL\b/g, "improving")
    .replace(/@\d\/8/g, "of 8");
}
function scWordsScrubHtml(html) {
  return String(html || "")
    .replace(/>([^<]*)</g, (_, t) => ">" + scWordsScrub(t) + "<")
    .replace(/\btitle="([^"]*)"/g, (_, t) => 'title="' + scWordsScrub(t) + '"');
}
if (typeof window !== "undefined") window.scWordsScrub = scWordsScrub;

// ---------------------------------------------------------------- A.1 copy
// The ONE hover micro-copy registry lives in ui/js/copy.js (window.SATMapsCopy)
// and is inlined before this file. These three wrappers are the only accessors
// here: no sentence is ever re-worded in this file, and a sandbox without the
// registry (the Node harnesses) renders exactly what it rendered before.
function scCopy(key, extra) {
  try {
    if (typeof window !== "undefined" && window.SATMapsCopy && typeof window.SATMapsCopy.title === "function") {
      return window.SATMapsCopy.title(key, extra);
    }
  } catch (_) { /* no registry (node sandbox) */ }
  return "";
}
// ` data-explain` + `title` — for an element with no title of its own.
function scCopyAttr(key, extra) {
  try {
    if (typeof window !== "undefined" && window.SATMapsCopy && typeof window.SATMapsCopy.attrs === "function") {
      return window.SATMapsCopy.attrs(key, extra);
    }
  } catch (_) { /* no registry */ }
  return "";
}
// ` data-explain` + the aria-describedby pointer — for an element that already
// writes its own, value-bearing title (never overwritten).
function scCopyMark(key) {
  if (!key || !scCopy(key)) return "";
  return ` data-explain="${key}" aria-describedby="exp-${key}"`;
}

// ---------------------------------------------------------------- 1) traffic lights
// Frozen mapping: L liquidity · T trend · B base · E event risk.
// pass = ● filled · caution = ◐ half · fail = ○ hollow · unknown = ⊘ dashed
// ring. Fill SHAPE carries the state as well as colour, the letter keeps it
// readable without either. Null/missing input is unknown, never a pass.
function tlLiquidityFloorCr() {
  // The app already owns this number: GATES_CONFIG.turnoverFloor.minCr is the
  // constant the DISARMED badge prints. Reused here, not re-invented.
  try {
    if (typeof GATES_CONFIG !== "undefined" && GATES_CONFIG && GATES_CONFIG.turnoverFloor &&
        isFinite(GATES_CONFIG.turnoverFloor.minCr) && GATES_CONFIG.turnoverFloor.minCr > 0) {
      return GATES_CONFIG.turnoverFloor.minCr;
    }
  } catch (e) { /* TDZ — config block not evaluated yet */ }
  return 3.0;
}
function tlLiquidity(r) {
  const minCr = tlLiquidityFloorCr();
  const a = r ? r.adtvCr : null;
  if (a === null || a === undefined || !isFinite(a)) {
    return { key: "L", state: "unknown", reason: `no 20-day ADTV in this row (liquidity floor ₹${minCr}Cr)` };
  }
  return a >= minCr
    ? { key: "L", state: "pass", reason: `ADTV ${scAdtv(a)} ≥ ₹${minCr}Cr liquidity floor` }
    : { key: "L", state: "fail", reason: `ADTV ${scAdtv(a)} < ₹${minCr}Cr liquidity floor` };
}
function tlTrend(r) {
  const a = r ? r.above200 : undefined;
  if (a === true) return { key: "T", state: "pass", reason: "above the 200DMA" };
  if (a === false) return { key: "T", state: "fail", reason: "below the 200DMA" };
  return { key: "T", state: "unknown", reason: "200DMA gate unavailable — above200 missing in this row" };
}
function tlBase(r) {
  if (!r) return { key: "B", state: "unknown", reason: "no row" };
  // the same failed-base read the stage chips use (primaryStage -> lcStageOf)
  let stage = null;
  try { if (typeof primaryStage === "function") stage = primaryStage(r); } catch (_) { stage = null; }
  if (stage === "played") {
    return { key: "B", state: "fail", reason: "base failed — lifecycle stage 'played' (close below the base low)" };
  }
  if (r.wideBase) {
    return { key: "B", state: "unknown", reason: "base present but wider than 2.5× ADR — plan graded, so B is not a pass" };
  }
  const geom = (r.baseHi !== null && r.baseHi !== undefined && r.baseLo !== null && r.baseLo !== undefined);
  if (geom) {
    return { key: "B", state: "pass", reason: `base present ₹${r.baseLo}–₹${r.baseHi}${r.lc ? "" : "; lifecycle not reported in this row"}` };
  }
  if (stage) return { key: "B", state: "pass", reason: `lifecycle stage '${stage}' — base rectangle not carried in this row` };
  return { key: "B", state: "unknown", reason: "no base identified — no base high/low and no lifecycle record" };
}
function tlEvent(r) {
  const h = r ? r.hazards : undefined;
  if (h === undefined || h === null) {
    return { key: "E", state: "unknown", reason: "event risk unknown — hazards field missing in this row" };
  }
  const list = Array.isArray(h) ? h.filter(Boolean) : [];
  if (list.length) return { key: "E", state: "caution", reason: `hazard flag${list.length > 1 ? "s" : ""}: ${list.join(", ")}` };
  const cat = (r.epCatalyst && r.epCatalyst.type) ? ` · event tag ${r.epCatalyst.type}${r.epCatalyst.period ? " " + r.epCatalyst.period : ""}` : "";
  return { key: "E", state: "pass", reason: `no hazard flags${cat}` };
}
// Returns "<span class='tl-set'>…</span>": four lights, always L T B E, each
// emitted as class "tl tl-pass" / "tl tl-caution" / "tl tl-fail" / "tl tl-unknown"
// (shapes defined once in ui/css/app.css). title on each light = one-line
// reason ("T unknown — 200DMA gate unavailable").
function makeTrafficLights(r, opts) {
  const o = opts || {};
  const lights = [tlLiquidity(r), tlTrend(r), tlBase(r), tlEvent(r)];
  const extra = o.cls ? " " + o.cls : "";
  const aria = lights.map((l) => `${l.key} ${l.state}`).join(", ");
  return `<span class="tl-set${extra}" role="img" aria-label="${scEsc(aria)}"${scCopyMark("tl-lights")}>` +
    lights.map((l) =>
      `<span class="tl tl-${l.state}" data-tl="${l.key}" title="${l.key} ${l.state} — ${scEsc(l.reason)}"${scCopyMark("tl-lights")}>${l.key}</span>`
    ).join("") + `</span>`;
}

// ---------------------------------------------------------------- 2) geometry strip
// The ADR unit is defined ONCE, in levels.js (window.planStopAdr): the same
// formula computeLevels returns as stopAdr. Never rupees ÷ percent.
function g1AdrWidth(pivot, stop, adrPct) {
  if (typeof window.planStopAdr !== "function") return null;
  return window.planStopAdr(pivot, stop, adrPct);
}
// One shared read of the row's plan — computeLevels IS the source, plus the ADR
// ruler inputs. ok:false carries the reason the strip cannot be drawn.
// A wide stop is GRADED (sized down + flagged), so it is not a reason to
// withhold the strip — only a missing plan or a missing ADR is.
function g1PlanFor(r) {
  if (!r) return { ok: false, why: "no row" };
  const lv = scLevels(r);
  if (!lv) {
    const geom = (r.baseHi !== null && r.baseHi !== undefined && r.baseLo !== null && r.baseLo !== undefined);
    if (!geom) return { ok: false, why: "no base geometry — base high/low missing in this row" };
    // The refusal sentence is composed by scNoPlanLine() as "no plan — <why>", so
    // this fallback must never start with "no plan" itself (it read as the stutter
    // "no plan — no plan in this row — nothing to draw" on the Beginner Story lead).
    return { ok: false, why: (r.planNote && String(r.planNote)) ? String(r.planNote) : "the row carries base high/low but no published entry/stop/target" };
  }
  const adrPct = (r.adr20 !== null && r.adr20 !== undefined) ? r.adr20 : ((r.atrp20 !== null && r.atrp20 !== undefined) ? r.atrp20 : null);
  if (!(adrPct !== null && adrPct !== undefined && isFinite(adrPct) && adrPct > 0)) {
    return { ok: false, why: "ADR unavailable — adr20/atrp20 missing, no ADR ruler" };
  }
  return { ok: true, pivot: lv.pivot, stop: lv.stop, adrPct, lv, adrWide: lv.stopAdr };
}
// The plan block's ONE refusal sentence (guide §3.2: no bare em-dashes — every
// blank carries its reason).
function scNoPlanLine(r, why) {
  const reason = why || ((r && r.planNote && String(r.planNote)) ? String(r.planNote)
    : ((r && r.planFamily) ? `${r.planFamily} has no published levels in this payload`
      : "no plan family and no base in this payload"));
  return `no plan — ${reason}`;
}
// Inline SVG, full card width × 28px (22px in the beginner row). No library.
// Markers: stop (left) · current price (dot) · pivot/trigger (right); an ADR
// ruler beneath — one tick per 1 ADR — then the two labels:
//   left  = the signed distance from price to the trigger, in % AND ADR
//           (ONE sign convention: + = price must rise)
//   right = "stop x.x ADR" + the stop band word, taken from the plan
function makeG1Strip(r, plan, opts) {
  const o = opts || {};
  const h = o.height || 31;
  const words = (o.forceWords === true) || SC_IS_BEGINNER(o.mode || scMode());
  const p = plan || g1PlanFor(r);
  if (!p.ok) {
    return `<div class="rc-g1 rc-g1-off sc-geom${o.compact ? " rc-g1-sm" : ""}" title="${scEsc("one named gap: this block cannot be drawn from real inputs, so nothing is invented")}"${scCopyMark("strip-g1")}><span class="rc-g1-note">${scEsc(scNoPlanLine(r, p.why))}</span></div>`;
  }
  const { pivot, stop, adrPct, adrWide } = p;
  const close = (r && r.px !== null && r.px !== undefined && isFinite(r.px)) ? r.px : null;
  let lo = Math.min(stop, pivot, close !== null ? close : stop);
  let hi = Math.max(stop, pivot, close !== null ? close : stop);
  if (!(hi > lo)) hi = lo + 1;
  const pad = (hi - lo) * 0.04;
  lo -= pad; hi += pad;
  const posOf = (v) => 6 + 88 * ((v - lo) / (hi - lo)); // 6% … 94% of the card width
  const xStop = posOf(stop), xPivot = posOf(pivot), xPx = close !== null ? posOf(close) : null;
  const toTrig = p.lv ? p.lv.distPct : null;    // the helper's own signed distance
  const toTrigAdr = p.lv ? p.lv.distAdr : null;
  // M5 (addendum §2): distances are stated in WORDS — "4.9% above trigger ·
  // 1.4 ADR", never "−4.9% past trigger" (a trader reads the sign backwards).
  // ONE implementation (window.planDistanceWords), so the strip and the plan
  // block can never disagree about the direction.
  const distWords = (typeof window.planDistanceWords === "function") ? window.planDistanceWords(p.lv) : "—";
  const leftTxt = toTrig === null ? "— distance (close unavailable)"
    : `${distWords}${toTrigAdr === null ? "" : (words ? ` · ${Math.abs(toTrigAdr).toFixed(1)} normal days' moves` : ` · ${Math.abs(toTrigAdr).toFixed(1)} ADR`)}`;
  // The band word comes from the plan (lv.stopBand via planStopBandCopy's tone):
  // never hardcoded — a hardcoded "wide" contradicted the drawer for normal rows.
  const bandWord = (p.lv && p.lv.stopBand) ? p.lv.stopBand : null;
  const bandTone = (function () {
    try { const c = window.planStopBandCopy(p.lv); return c ? c.tone : null; } catch (_) { return null; }
  })();
  const bandPlain = bandWord === "normal" ? "normal" : (bandWord === "wide" ? "wide" : (bandWord === "refuse" ? "refused" : null));
  const rightTxt = adrWide === null ? "stop — ADR unavailable"
    : (words
      ? `stop width: ${bandPlain || "—"}`
      : `stop ${adrWide.toFixed(1)} ADR${bandPlain ? " " + bandPlain : ""}`);
  const title = `stop ₹${stop} → trigger ₹${pivot} · stop width = ((trigger - stop) / trigger × 100) / adr20 = ((${pivot} - ${stop}) / ${pivot} × 100) / ${adrPct} = ${adrWide !== null ? adrWide.toFixed(2) : "—"} ADR` +
    `${bandWord ? ` · band word from the plan: ${bandWord}${bandTone ? ` (${bandTone})` : ""}` : ""}`;
  const compact = !!o.compact;
  // y positions re-cut for the >= 11px labels the card requires (Checkpoint C):
  // caption row, axis, the ADR ruler, then the two numbers under it. M6: the rows
  // are spaced so the caption boxes, the marker dots and the number boxes cannot
  // touch (measured — the audit's `.sc-geo *` overlap set is exactly these
  // siblings: caps vs markers was 12.5/20.5px² before this spacing).
  const capY = 9;
  const axisY = 16;
  const tickY1 = 17;
  const tickY2 = 21;
  const numY = 29;
  // ADR ruler: one tick per 1 ADR, measured off the stop (1 ADR = adrPct% of price)
  const adrPrice = (adrPct / 100) * (close !== null ? close : pivot);
  let ticks = "";
  let n = 0;
  for (let lvl = stop; lvl <= hi + 1e-9 && n < 12; lvl += adrPrice, n++) {
    const x = posOf(lvl).toFixed(1);
    ticks += `<line class="rc-g1-tick${n === 0 ? " rc-g1-tick-base" : ""}" x1="${x}%" y1="${tickY1}" x2="${x}%" y2="${tickY2}"/>`;
  }
  return `<div class="rc-g1 sc-geom${compact ? " rc-g1-sm" : ""}" title="${scEsc(title)}"${scCopyMark("strip-g1")}>` +
    `<svg class="rc-g1-svg sc-geo" width="100%" height="${h}" role="img" aria-label="${scEsc(`geometry: stop ${stop}, price ${close === null ? "unknown" : close}, trigger ${pivot}; ${leftTxt}, ${rightTxt}`)}">` +
      `<text class="rc-g1-cap" x="6%" y="${capY}" text-anchor="start">stop</text>` +
      `<text class="rc-g1-cap" x="94%" y="${capY}" text-anchor="end">trigger</text>` +
      `<line class="rc-g1-axis" x1="6%" y1="${axisY}" x2="94%" y2="${axisY}"/>` +
      `<circle class="rc-g1-mk rc-g1-mk-stop" cx="${xStop.toFixed(1)}%" cy="${axisY}" r="2.2"/>` +
      (xPx !== null ? `<circle class="rc-g1-mk rc-g1-mk-px" cx="${xPx.toFixed(1)}%" cy="${axisY}" r="2.6"/>` : "") +
      `<circle class="rc-g1-mk rc-g1-mk-pivot" cx="${xPivot.toFixed(1)}%" cy="${axisY}" r="2.2"/>` +
      ticks +
      `<text class="rc-g1-num num sc-geo-l" x="6%" y="${numY}" text-anchor="start">${leftTxt}</text>` +
      `<text class="rc-g1-num num sc-geo-r" x="94%" y="${numY}" text-anchor="end">${rightTxt}</text>` +
    `</svg></div>`;
}

// ---------------------------------------------------------------- 3) consequence + why
// "Risk if stopped: -₹{risk} · {shares} sh · if locked -5%: -₹{lockLoss}" where
// risk = shares × risk-per-share and lockLoss = shares × close × 0.05, all from
// computeLevels(row) at the app's current capital/risk settings.
// THIS LINE IS THE ONLY PLACE THE WORD "risk" APPEARS ON A CARD (guide §3.1/§5.4):
// the badge, the levels grid and the binding words below never repeat it.
function g1LiquidityRatio(plan, r) {
  if (!plan || !plan.ok) return null;
  const adtvCr = r ? r.adtvCr : null;
  if (adtvCr === null || adtvCr === undefined || !isFinite(adtvCr) || adtvCr <= 0) return null;
  // D2 (addendum §3.1): the cap is the plan's own liquidity cap (1% standard /
  // 2% aggressive, levels.js) — the same number the sizing used, so the meter's
  // "cap ₹X" and the shares can never disagree.
  const capPct = (plan.lv && isFinite(plan.lv.liqCapPct)) ? plan.lv.liqCapPct : 1;
  const capRs = (plan.lv && plan.lv.liqCapRs !== null && plan.lv.liqCapRs !== undefined && isFinite(plan.lv.liqCapRs))
    ? plan.lv.liqCapRs : adtvCr * 1e7 * capPct / 100;
  const pos = plan.lv.shares * plan.lv.entryPrice;  // shares × the price they are planned at
  return { pos, onePctAdtv: capRs, capRs: capRs, capPct: capPct, ratio: capRs > 0 ? pos / capRs : null };
}
// The binding constraint in words — deliberately without the word "risk" (that
// word belongs to the consequence line only). M3: the liquidity cap is a real
// cap now, so it is named with its own numbers (position vs the % of daily
// turnover that capped it).
function scBindingWords(lv, plan, r) {
  const shares = lv.shares;
  const s = scState();
  if (shares <= 0) {
    return `no size fits: the ${s.riskPct}% budget ${scRupees(Number(s.capital) * (Number(s.riskPct) / 100))} ÷ ₹${lv.riskPerShare.toFixed(2)} per share = 0 shares`;
  }
  if (lv.binding === "liquidity") {
    const pct = (lv.liqCapPct !== null && lv.liqCapPct !== undefined) ? lv.liqCapPct : 1;
    const turnover = (lv.liqCapRs !== null && lv.liqCapRs !== undefined) ? scRupees(lv.liqCapRs * 100 / pct) : "—";
    return `liquidity limit sets size (${scRupees(shares * lv.entryPrice)} = ${pct}% of ${turnover} daily traded value)`;
  }
  if (lv.binding === "exposure") return `maximum exposure sets size (${s.maxExpPct}% of ${scRupees(Number(s.capital))})`;
  if (lv.binding === "viability") return `no usable position size at this stop (round-trip costs exceed the allowed share of risk)`;
  return `the ${s.riskPct}% risk budget sets size (${s.riskPct}% of ${scRupees(Number(s.capital))})`;
}
function makeConsequenceLines(r, plan, opts) {
  const o = opts || {};
  const p = plan || g1PlanFor(r);
  const cls = `rc-conseq sc-conseq${o.compact ? " rc-conseq-sm" : ""}`;
  const clsWhy = `rc-why sc-why${o.compact ? " rc-why-sm" : ""}`;
  if (!p.ok) {
    return { conseq: `<div class="${cls}" title="${scEsc(p.why)}"${scCopyMark("conseq")}>${scEsc(scNoPlanLine(r, p.why))}</div>`, why: "" };
  }
  const lv = p.lv;
  const shares = lv.shares;
  const close = (r && r.px !== null && r.px !== undefined && isFinite(r.px)) ? r.px : null;
  const riskRs = lv.riskRupees;                                  // = shares × riskPerShare
  const lockLoss = close !== null ? shares * close * 0.05 : null; // NSE −5% locked worst case
  const sizingContext = window.planSizingInputsLine(lv);
  const conseq = `<div class="${cls}" title="${scEsc("money at stake if the stop is hit, at this app's capital and % settings — the only line on the card that shows it")}"${scCopyMark("conseq")}>` +
    `Risk if stopped: <b class="num">−₹${Math.round(riskRs).toLocaleString("en-IN")}</b> · ` +
    `<span class="num">${shares}</span> shares · if locked −5%: <b class="num">${lockLoss === null ? "— (close unavailable)" : "−₹" + Math.round(lockLoss).toLocaleString("en-IN")}</b> · ${scEsc(sizingContext)}</div>`;
  const why = `<div class="${clsWhy}"${scCopyAttr("why-size")}>Why ${shares} shares: ${scBindingWords(lv, p, r)} · ${scEsc(sizingContext)}</div>`;
  return { conseq, why };
}

// ── M4 (addendum §2): the reward the plan promises — target and R:R ─────────
// rr is computeLevels' own number (from the entry actually planned); below 1.0
// it is the negative, flagged reading Unidesk shows ("0.7R !"). A plan with no
// published target says so — the R:R is withheld, never invented.
function scRewardHtml(lv) {
  if (!lv) return `<span class="sc-rr sc-rr-none" title="no plan for this row — no reward to state">— <span class="cr-why">no plan</span></span>`;
  // the passed-target rule (owner review 2026-09-23, P3-84): a target at or
  // behind TODAY's close is not a reward — the ratio is withheld, never a plus.
  const tState = (typeof window.planTargetState === "function") ? window.planTargetState(lv) : { state: "live", rr: lv.rr };
  const rr = (tState.state === "live" && tState.rr !== null && isFinite(tState.rr)) ? tState.rr : null;
  const shortfall = lv.rrShortfall === true;
  const rrTxt = tState.state === "passed" ? "passed"
    : (shortfall ? `${rr !== null ? rr.toFixed(1) : "—"}R thin` : (rr !== null ? `${rr.toFixed(1)}R` : "—"));
  const passedWhy = `the target ₹${Number(lv.target).toFixed(2)} is at or behind tonight's close${tState.px ? ` ₹${Number(tState.px).toFixed(2)}` : ""} — target already passed; reward-to-risk unavailable`;
  const rrHtml = (tState.state === "passed")
    ? `<span class="sc-rr sc-rr-bad" title="${scEsc(passedWhy)}">${rrTxt}</span>`
    : (shortfall
      ? `<span class="sc-rr sc-rr-bad" title="${scEsc(`thin overhead: best target only ${rr !== null ? rr.toFixed(1) : "—"}R — no candidate level above the entry clears the profile's minimum`)}">${rrTxt}</span>`
      : (rr !== null && rr < 1)
        ? `<span class="sc-rr sc-rr-bad" title="reward-to-risk below 1 — the target is closer than the stop">${rrTxt} !</span>`
        : `<span class="sc-rr" title="reward-to-risk: target distance divided by stop distance">${rrTxt}</span>`);
  const target = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target) : null;
  const src = (typeof window.planTargetSourceWord === "function") ? window.planTargetSourceWord(lv) : null;
  const targetTxt = target !== null ? `target ₹${target.toFixed(1)}${src ? ` (${src})` : ""}`
    : (lv.targetFlag === "no-overhead" ? "no overhead level found" : "no target — none published");
  const targetTitle = target === null
    ? (lv.targetFlag === "no-overhead"
      ? "no candidate target sits above the entry in this payload — the R-ladder below still shows the trade's own R multiples"
      : "this plan publishes no target — the R:R is withheld, never invented")
    : (tState.state === "passed"
      ? `the plan's own target ₹${target.toFixed(1)} is at or behind tonight's close${tState.px ? ` ₹${Number(tState.px).toFixed(1)}` : ""} — target already passed; reward-to-risk unavailable`
      : `the plan's own published target ₹${target.toFixed(1)}${src ? ` (${src})` : ""} — the same level the chart's target line draws`);
  return `<span class="sc-rw"><span class="sc-rw-target num" title="${scEsc(targetTitle)}">${scEsc(targetTxt)}</span> ${rrHtml}</span>`;
}

// ---------------------------------------------------------------- 4) meters
// One row: stop room · cleanliness · liquidity · Q score. Segments are real
// <span>s (never glyphs). Plain labels keep their exact raw values.
//   stop room   = the plan's own entry→stop reading in ADR units (M2: the same
//                 number as stopAdr, always ≥ 0), 4 bands (guide §3.1 row 8):
//                 ≥1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise
//   cleanliness = the row's chopscore · <50 clean · 50–60 moderate · ≥60 choppy
//   liquidity   = position value vs 1% of ADTV · ≤25% deep · ≤100% OK · >100% thin
//   Q score     = qScore (0–100) with qCoverage as "@n/8 inputs available";
//                 Beginner words use the app's own 70/40 cuts (strong/fair/weak)
// `key` is the registry key for this meter. The cell keeps its own numbers (the
// `title` argument) and the label carries the definition + the decipher line, so
// a reader who hovers the word "cleanliness" learns what it is and what a "—" means.
function wmCell(label, ticks, total, word, title, key, tone) {
  let bar = "";
  for (let i = 0; i < total; i++) bar += `<span class="wm-tick${i < ticks ? " on" : ""}" aria-hidden="true"></span>`;
  const toneCls = (tone === "breach") ? " wm-breach" : ((tone === "none") ? " wm-unknown" : "");
  return `<span class="wm${toneCls}" title="${scEsc(title)}"${scCopyMark(key)}><span class="wm-label"${scCopyAttr(key, title)}>${label}</span>` +
    `<span class="wm-bar">${bar}</span><span class="wm-word num${toneCls}"${scCopyMark(key)}>${word}</span></span>`;
}
function makeWordMeters(r, plan, opts) {
  const o = opts || {};
  const p = plan || g1PlanFor(r);
  const words = (o.forceWords === true) || SC_IS_BEGINNER(o.mode || scMode());

  // stop room — the plan's entry→stop reading in ADR units (M2). The old meter
  // filled from the signed price→trigger distance and printed "stop room −1.7
  // ADR" beside a "wide" band word; stopRoomAdr is the same number the band
  // reads, so the two can never contradict.
  let cellStop;
  const roomAdr = (p.ok && p.lv && p.lv.stopRoomAdr !== null && p.lv.stopRoomAdr !== undefined) ? p.lv.stopRoomAdr : null;
  // D1 (addendum §3.1): stop room is a DISTANCE — negative is impossible. A
  // negative reading is the price sitting below the stop: a different state,
  // rendered as itself (`price below stop — plan void`), never as −0.8 ADR.
  const belowStop = !!(p.ok && p.lv && p.lv.entryPrice !== null && p.lv.entryPrice !== undefined
    && p.lv.stop !== null && p.lv.stop !== undefined && isFinite(p.lv.entryPrice) && isFinite(p.lv.stop)
    && p.lv.entryPrice <= p.lv.stop);
  if (belowStop) {
    cellStop = wmCell("stop room", 0, 4, "price below stop — plan void",
      `price ₹${Number(p.lv.entryPrice).toFixed(2)} sits at or below the stop ₹${Number(p.lv.stop).toFixed(2)} — the plan is void; stop room is a distance and is never negative`, "meter-stop", "breach");
  } else if (roomAdr !== null && isFinite(roomAdr) && roomAdr >= 0) {
    const word = roomAdr >= 1.5 ? "roomy" : (roomAdr >= 1.0 ? "OK" : (roomAdr >= 0.75 ? "tight" : "inside noise"));
    const ticks = roomAdr >= 1.5 ? 4 : (roomAdr >= 1.0 ? 3 : (roomAdr >= 0.75 ? 2 : 1));
    cellStop = wmCell("stop room", ticks, 4, words ? word : `${roomAdr.toFixed(1)} ADR`,
      `${roomAdr.toFixed(2)} ADR from the planned entry to the stop (stop room — whether the stop sits outside normal noise; the same number as the stop width) — ≥1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise`, "meter-stop");
  } else {
    cellStop = wmCell("stop room", 0, 4, "— stop room not computed",
      p.ok ? "stop room not computed — the plan carries no ADR unit, so the distance cannot be stated in ADR" : p.why, "meter-stop", "none");
  }

  // cleanliness — the row's chopscore field
  let cellClean;
  const chop = (r && (r.chopscore !== null && r.chopscore !== undefined ? r.chopscore
    : (r.chopScore !== null && r.chopScore !== undefined ? r.chopScore
    : (r.chop !== null && r.chop !== undefined ? r.chop : null)))) ?? null;
  if (chop !== null && isFinite(chop)) {
    const word = chop < 50 ? "clean" : (chop < 60 ? "moderate" : "choppy");
    const ticks = chop < 50 ? 3 : (chop < 60 ? 2 : 1);
    cellClean = wmCell("cleanliness", ticks, 3, words ? word : `${Number(chop).toFixed(1)}`,
      `chopscore ${chop} — <50 clean · 50–60 moderate · ≥60 choppy`, "meter-clean");
  } else {
    // Fix 2026-09-26: every card carried an empty "▯▯▯ — chop score not
    // computed" meter (chopscore is absent from this build's rows). Rather than
    // an always-empty meter, the cell is omitted entirely; `.wm-row` is a flex
    // row with `gap`, so dropping one cell leaves no dangling separator.
    cellClean = "";
  }

  // liquidity — position value vs 1% of ADTV (D2: stated as a CAP, breach-coloured)
  let cellLiq;
  const liq = g1LiquidityRatio(p, r);
  if (liq && liq.ratio !== null) {
    const over = liq.ratio > 1;
    const word = liq.ratio <= 0.25 ? "deep" : (liq.ratio <= 1 ? "OK" : "thin");
    const ticks = liq.ratio <= 0.25 ? 3 : (liq.ratio <= 1 ? 2 : 1);
    const capLine = `position ${scRupees(liq.pos)} · cap ${scRupees(liq.onePctAdtv)} (${liq.capPct !== null && liq.capPct !== undefined ? liq.capPct : 1}% of ADTV) — ${over ? "over cap" : "within cap"}`;
    cellLiq = wmCell("liquidity", ticks, 3, words ? (over ? "over cap" : word) : capLine,
      `${capLine} · the cap is a share of the 20-day ADTV — ≤25% deep · ≤100% OK · >100% thin${over ? " · this position is over the cap and will be sized down or refused" : ""}`, "meter-liq", over ? "breach" : undefined);
  } else {
    cellLiq = wmCell("liquidity", 0, 3, "— ADTV not in this row", p.ok ? "ADTV missing in this row — fill risk unknown" : p.why, "meter-liq", "none");
  }

  // Q score — qScore with qCoverage (how many of the 8 quality inputs exist)
  let cellQ;
  const q = scNum(r ? r.qScore : null);
  const cov = scNum(r ? r.qCoverage : null);
  if (q !== null) {
    const covTxt = (cov !== null) ? `${cov}/8` : "—/8";
    const word = q >= 70 ? "strong" : (q >= 40 ? "fair" : "weak");
    const ticks = Math.max(1, Math.min(4, Math.round(q / 25)));
    cellQ = wmCell("quality", ticks, 4, words ? word : `Q ${Math.round(q)} @${covTxt}`,
      `quality score ${Math.round(q)} of 100 · ${cov !== null ? cov : "—"} of 8 inputs available${words ? " (strong ≥70 · fair 40–69 · weak <40)" : ""}`, "meter-quality");
  } else {
    cellQ = wmCell("quality", 0, 4, "—", "qScore not in this row's payload — quality unknown, not 'good'", "meter-quality");
  }
  return `<div class="wm-row sc-meters${o.compact ? " wm-row-sm" : ""}"${scCopyMark("meters")}>${cellStop}${cellClean}${cellLiq}${cellQ}</div>`;
}

// ---------------------------------------------------------------- 5) mini-candles
// "40 real mini-candles with the trigger line drawn on them", in the drawer's
// own price-line language (dashed, coloured, labelled). Real history only — the
// last 40 bars the row already carries (getStockCandles -> CANDLE_STORE, or an
// explicitly attached row.candles). Nothing is synthesised: when the store has
// nothing for the symbol, or the plan is withheld, the whole block is omitted
// rather than drawn from filler. One paint pass per card while the card is being
// built; no observers, no animation loop, no library.
const MINI_CANDLES_MAX = 40;
const MINI_CANDLES_H = 64;   // css px (guide §3.1 row 4: canvas 100% width × 64px)
const MINI_CANDLES_W = 260;  // nominal width until the card can be measured
const MINI_CANDLES_PAD = 3;  // top/bottom inset that holds the wick extremes
const MINI_UP_INK = "#00e0a4";      // the app's up candle
const MINI_DOWN_INK = "#ff4d6a";    // the app's down candle
const MINI_PIVOT_INK = "#4cc2ff";   // the app's trigger/accent ink
const MINI_STOP_INK = "#f0616d";    // the app's negative ink
const MINI_DASH = [3, 3];           // guide §3.1 row 4: dash 3/3 on both lines

// ── THE CANDLE SIZE FLOOR — one block (owner defect 2026-09-23) ─────────────
// The Focus-Zone card's mini chart measured 1208×69 css px = 17.5:1 with ~30px
// candle bodies: a barcode, not a chart. A candlestick has to show four prices in
// the height it is given, so it renders ONLY when the pane can pay for them.
// Below EITHER floor the same bars draw as a close LINE + a 7% area tint (inside
// the owner's 6–8% band) with the SAME dashed trigger/stop lines — same data,
// same level language, no invented values, and the block is stamped with its mode
// (`data-mode`) so a probe can read what was actually painted.
const MIN_CANDLE_PANE_H = 120;      // css px tall — under this a body + wicks merge
const MIN_CANDLE_BAR_W = 4;         // css px per bar — under this candles merge sideways
const MIN_LINE_ANNOTATIONS = 3;     // line mode keeps only the most recent ≤3 callouts
const MINI_LINE_W = 1.5;            // the close line's width (the app's line weight)
const MINI_LINE_TINT_UP = "rgba(0,224,164,0.07)";
const MINI_LINE_TINT_DOWN = "rgba(255,77,106,0.07)";
// "candle" | "line" — the ONE place the choice is made (mountMiniCandles, the FZ
// card's chart and the expanded card's mini chart all paint through it).
function miniChartMode(cssW, cssH, nBars) {
  const barW = (cssW && nBars) ? (cssW / nBars) : 0;
  return (cssH >= MIN_CANDLE_PANE_H && barW >= MIN_CANDLE_BAR_W) ? "candle" : "line";
}
// The line half of the rule. Same geometry helper as the candle pass (so the y
// window still folds in pivot + stop and both dashes stay on screen).
function paintMiniLine(ctx, bars, pivot, stop, cssW, cssH, o) {
  const opts = o || {};
  const g = miniCandleGeometry(bars, pivot, stop, cssW, cssH);
  const n = bars.length;
  const up = n > 1 ? bars[n - 1].c >= bars[0].c : true;
  const ink = up ? MINI_UP_INK : MINI_DOWN_INK;
  const base = g.yOf(g.lo);
  // 1 · the area tint (7%) under the close path
  ctx.beginPath();
  ctx.moveTo(g.xOf(0), base);
  for (let i = 0; i < n; i++) ctx.lineTo(g.xOf(i), g.yOf(bars[i].c));
  ctx.lineTo(g.xOf(n - 1), base);
  ctx.closePath();
  ctx.fillStyle = up ? MINI_LINE_TINT_UP : MINI_LINE_TINT_DOWN;
  ctx.fill();
  // 2 · the close line
  ctx.beginPath();
  for (let i = 0; i < n; i++) {
    const x = g.xOf(i), y = g.yOf(bars[i].c);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.strokeStyle = ink;
  ctx.lineWidth = MINI_LINE_W;
  if (ctx.lineJoin) ctx.lineJoin = "round";
  ctx.stroke();
  // 3 · annotations: the most recent ≤ MIN_LINE_ANNOTATIONS only (today the mini
  //     painter is handed none — the cap is the rule the line mode obeys).
  const anns = Array.isArray(opts.annotations) ? opts.annotations.slice(-MIN_LINE_ANNOTATIONS) : [];
  if (anns.length && ctx.fillText) {
    ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    anns.forEach((a, k) => {
      const i = (a && typeof a.i === "number" && a.i >= 0 && a.i < n) ? a.i : (n - 1 - (anns.length - 1 - k));
      const x = g.xOf(Math.max(0, Math.min(n - 1, i)));
      ctx.strokeStyle = MINI_PIVOT_INK;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, cssH);
      ctx.stroke();
      ctx.fillStyle = MINI_PIVOT_INK;
      ctx.fillText(String((a && a.text) || ""), x, 1);
    });
  }
  // 4 · the same dashed level lines the candle mode draws (trigger + stop)
  const yPivot = g.yOf(pivot), yStop = g.yOf(stop);
  const labP = `trigger ₹${mcPrice(pivot)}`, labS = `stop ₹${mcPrice(stop)}`;
  const xS = (Math.abs(yPivot - yStop) < 12) ? Math.min(Math.max(2, cssW - 6), 2 + mcTextW(ctx, labP) + 6) : 2;
  miniPriceLine(ctx, labP, yPivot, MINI_PIVOT_INK, cssW, 2);
  miniPriceLine(ctx, labS, yStop, MINI_STOP_INK, cssW, xS);
  return { mode: "line", annotations: anns.length };
}
// The card prints ONE reason when geometry is withheld. Every other block that
// cannot be drawn points at that line instead of re-printing the same sentence
// (the chart row and the meters both do).
const MINI_GAP_POINTER = "geometry withheld — the reason is printed once, on the plan line";
function mcNum(v) { return (v === null || v === undefined || !isFinite(v)) ? null : Number(v); }
function mcPrice(v) { const s = Number(v).toFixed(1); return s.endsWith(".0") ? s.slice(0, -2) : s; }
// The last ≤40 real bars for this row (attached candles win over the store).
function miniBarsFor(r) {
  if (!r) return [];
  let bars = null;
  if (Array.isArray(r.candles) && r.candles.length) bars = r.candles;
  else {
    try {
      // this block also runs inside harness sandboxes that do not define the store
      if (typeof getStockCandles === "function") bars = getStockCandles(r);
    } catch (_) { bars = null; }
  }
  if (!Array.isArray(bars) || !bars.length) return [];
  return bars.slice(-MINI_CANDLES_MAX);
}
// [[o,h,l,c,v,date],…] (CANDLE_STORE) or {o,h,l,c} — one shape for everything below.
function miniBar(b) {
  if (!b) return null;
  const o = Array.isArray(b) ? mcNum(b[0]) : mcNum(b.o);
  const h = Array.isArray(b) ? mcNum(b[1]) : mcNum(b.h);
  const l = Array.isArray(b) ? mcNum(b[2]) : mcNum(b.l);
  const c = Array.isArray(b) ? mcNum(b[3]) : mcNum(b.c);
  if (o === null || h === null || l === null || c === null) return null;
  return { o, h, l, c };
}
function miniBars(r) { return miniBarsFor(r).map(miniBar).filter(Boolean); }
// Pure geometry (the harness recomputes it independently): the price window is
// the candles' own high/low plus pivot and stop, so both lines are always on
// screen; yOf() maps price -> css px inside the box, xOf() centres candle i.
function miniCandleGeometry(bars, pivot, stop, cssW, cssH) {
  const h = cssH || MINI_CANDLES_H;
  const pad = MINI_CANDLES_PAD;
  let lo = Infinity, hi = -Infinity;
  for (const b of bars) { if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; }
  if (pivot !== null && pivot !== undefined) { lo = Math.min(lo, pivot); hi = Math.max(hi, pivot); }
  if (stop !== null && stop !== undefined) { lo = Math.min(lo, stop); hi = Math.max(hi, stop); }
  if (!isFinite(lo) || !isFinite(hi) || !(hi > lo)) { const mid = ((lo + hi) / 2) || 0; lo = mid - 0.5; hi = mid + 0.5; }
  const plot = Math.max(1, h - pad * 2);
  const n = Math.max(1, bars.length);
  const slot = (cssW || MINI_CANDLES_W) / n;
  return {
    lo, hi, n, slot,
    yOf: (p) => pad + plot * (1 - (p - lo) / (hi - lo)),
    xOf: (i) => slot * (i + 0.5),
  };
}
function mcTextW(ctx, text) {
  try { return ctx.measureText ? ctx.measureText(text).width : String(text).length * 5.4; }
  catch (_) { return String(text).length * 5.4; }
}
// One dashed, labelled price line — the chart workspace's own language
// (dashed 3/3, value on its own plate).
function miniPriceLine(ctx, text, y, ink, cssW, x) {
  if (ctx.save) ctx.save();
  if (ctx.setLineDash) ctx.setLineDash(MINI_DASH);
  ctx.strokeStyle = ink;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(0, y);
  ctx.lineTo(cssW, y);
  ctx.stroke();
  if (ctx.setLineDash) ctx.setLineDash([]);
  ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  const tw = mcTextW(ctx, text) + 8;
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x, y - 6.5, tw, 13);
  ctx.fillStyle = ink;
  if (ctx.fillText) ctx.fillText(text, x + 4, y);
  if (ctx.restore) ctx.restore();
  return tw;
}
// The block's HTML: a wrapper + one canvas, or "" (element omitted, never a
// broken canvas) when the plan is withheld / no candles / no geometry.
function makeMiniCandles(r, plan, opts) {
  const o = opts || {};
  const p = plan || g1PlanFor(r);
  const bars = miniBars(r);
  const pivot = p.ok ? mcNum(p.pivot) : null;
  const stop = p.ok ? mcNum(p.stop) : null;
  if (!p.ok || !bars.length || pivot === null || stop === null) return "";
  const h = Math.round(o.height || MINI_CANDLES_H);
  const label = `last ${bars.length} sessions, real candles · trigger ₹${mcPrice(pivot)} dashed · stop ₹${mcPrice(stop)} dashed`;
  return `<div class="rc-candles-wrap sc-chart" data-bars="${bars.length}" title="${scEsc(label)}"${scCopyMark("mini-candles")}>` +
    `<canvas class="rc-candles-cv" width="${MINI_CANDLES_W}" height="${h}" style="height:${h}px" role="img" aria-label="${scEsc(label)}"></canvas>` +
  `</div>`;
}
// The one paint pass. Guarded three ways — element absent (stub DOM, or the
// block above was omitted), no candles, no geometry — so it never throws and
// never draws without real inputs. DPR-aware: backing store = css px ×
// devicePixelRatio with the transform set, so candles stay crisp on HiDPI.
function paintMiniCandles(scope, r, opts) {
  const o = opts || {};
  try {
    if (!scope || typeof scope.querySelector !== "function") return false;
    const cv = scope.querySelector("canvas.rc-candles-cv");
    if (!cv || typeof cv.getContext !== "function") return false;      // no element -> no draw
    const bars = miniBars(r);
    const p = g1PlanFor(r);
    const pivot = p.ok ? mcNum(p.pivot) : null;
    const stop = p.ok ? mcNum(p.stop) : null;
    if (!bars.length || pivot === null || stop === null) return false; // no candles / no geometry -> no draw
    const cssH = o.height || MINI_CANDLES_H;
    let cssW = 0;
    if (typeof cv.clientWidth === "number" && cv.clientWidth > 8) cssW = cv.clientWidth;
    else if (cv.parentNode && typeof cv.parentNode.clientWidth === "number" && cv.parentNode.clientWidth > 8) cssW = cv.parentNode.clientWidth;
    if (!cssW) cssW = o.cssW || MINI_CANDLES_W;
    const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
    cv.width = Math.round(cssW * dpr);
    cv.height = Math.round(cssH * dpr);
    const ctx = cv.getContext("2d");
    if (!ctx) return false;
    if (typeof ctx.setTransform === "function") ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (ctx.clearRect) ctx.clearRect(0, 0, cssW, cssH);
    // The size floor (owner defect 2026-09-23): candles only when the pane is tall
    // enough and each bar wide enough; otherwise the close line + area tint. The
    // choice is stamped on the canvas so a probe reads what was painted.
    const mode = miniChartMode(cssW, cssH, bars.length);
    try {
      cv.setAttribute("data-mode", mode);
      cv.setAttribute("data-pane-w", String(Math.round(cssW)));
      cv.setAttribute("data-pane-h", String(Math.round(cssH)));
      cv.setAttribute("data-bar-w", (bars.length ? (cssW / bars.length).toFixed(2) : "0"));
      const wrap = (cv.parentNode && cv.parentNode.setAttribute) ? cv.parentNode : null;
      if (wrap) wrap.setAttribute("data-mode", mode);
      // The read line follows the mode: the block must never claim candles it did
      // not draw (and the tooltip sweep reads the wrap's title).
      const lab = mode === "line"
        ? `last ${bars.length} sessions, close line with a 7% area tint · trigger ₹${mcPrice(pivot)} dashed · stop ₹${mcPrice(stop)} dashed`
        : `last ${bars.length} sessions, real candles · trigger ₹${mcPrice(pivot)} dashed · stop ₹${mcPrice(stop)} dashed`;
      cv.setAttribute("aria-label", lab);
      if (wrap) wrap.setAttribute("title", lab);
    } catch (_) { /* the stamp is never fatal */ }
    if (mode === "line") {
      paintMiniLine(ctx, bars, pivot, stop, cssW, cssH, o);
      return true;
    }
    const g = miniCandleGeometry(bars, pivot, stop, cssW, cssH);
    // the base band (the FZ card's shaded base): the plan's own levels, 7% tint,
    // drawn UNDER the candles — never an invented box.
    const band = o.baseBand && isFinite(o.baseBand.hi) && isFinite(o.baseBand.lo) && o.baseBand.hi > o.baseBand.lo ? o.baseBand : null;
    if (band) {
      const yHi = g.yOf(band.hi), yLo = g.yOf(band.lo);
      ctx.fillStyle = "rgba(76,194,255,0.07)";
      ctx.fillRect(0, Math.min(yHi, yLo), cssW, Math.max(1, Math.abs(yLo - yHi)));
    }
    const bw = Math.max(1, Math.min(g.slot * 0.62, 6));
    for (let i = 0; i < bars.length; i++) {
      const b = bars[i];
      const ink = (b.c >= b.o) ? MINI_UP_INK : MINI_DOWN_INK;
      const x = g.xOf(i);
      ctx.strokeStyle = ink;
      ctx.fillStyle = ink;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, g.yOf(b.h));
      ctx.lineTo(x, g.yOf(b.l));
      ctx.stroke();
      const yTop = g.yOf(Math.max(b.o, b.c));
      const yBot = g.yOf(Math.min(b.o, b.c));
      ctx.fillRect(x - bw / 2, yTop, bw, Math.max(1, yBot - yTop));
    }
    const yPivot = g.yOf(pivot), yStop = g.yOf(stop);
    const labP = `trigger ₹${mcPrice(pivot)}`, labS = `stop ₹${mcPrice(stop)}`;
    // nearly-touching lines get their labels side by side, never on top of each other
    const xS = (Math.abs(yPivot - yStop) < 12) ? Math.min(Math.max(2, cssW - 6), 2 + mcTextW(ctx, labP) + 6) : 2;
    miniPriceLine(ctx, labP, yPivot, MINI_PIVOT_INK, cssW, 2);
    miniPriceLine(ctx, labS, yStop, MINI_STOP_INK, cssW, xS);
    // today's candle, highlighted: a 1px --bg outline box around the last bar
    if (o.highlightLast && bars.length) {
      const i = bars.length - 1;
      const x = g.xOf(i), hw = Math.max(3, bw / 2 + 2);
      const yTop = g.yOf(bars[i].h), yBot = g.yOf(bars[i].l);
      ctx.strokeStyle = MINI_PIVOT_INK;
      ctx.lineWidth = 1;
      ctx.strokeRect(x - hw, yTop - 2, hw * 2, Math.max(4, yBot - yTop + 4));
    }
    return true;
  } catch (_) {
    return false; // a draw failure must never break the card render
  }
}
// Insert-or-paint, used by the render hooks and by the store-ready pass below.
// If the card already carries the block it just draws. If it does not (the card
// was built before the gzip CANDLE_STORE resolved) the block is mounted in its
// template position — directly above the geometry strip — and then drawn. When
// there is still nothing real to draw, nothing is inserted and nothing is drawn.
function mountMiniCandles(scope, r, opts) {
  const o = opts || {};
  if (!scope || typeof scope.querySelector !== "function") return false;
  let cv = null;
  try { cv = scope.querySelector("canvas.rc-candles-cv"); } catch (_) { cv = null; }
  if (!cv) {
    const html = makeMiniCandles(r, o.plan || g1PlanFor(r), o);
    if (!html) return false;                                   // guard: still nothing real
    let host = scope, anchor = null;
    // Template position: the card's own chart row when it has one (the Tonight /
    // Shortlist card), else the legacy R2b hosts (radar card). The chart row must
    // come first in the selector list: on .s1-setup-card a bare ".sc-plan" matches
    // the plan row and would drop the candles into the wrong block.
    try { host = scope.querySelector(".sc-chart-row, .sc-plan, .s1-card-layer, .fz-chart") || scope; } catch (_) { host = scope; }
    let inChartRow = false;
    try { inChartRow = !!(host.classList && host.classList.contains("sc-chart-row")); } catch (_) { inChartRow = false; }
    try {
      anchor = inChartRow
        ? host.querySelector(".sc-stats")
        : host.querySelector(".rc-g1, .rc-conseq, .wm-row");
    } catch (_) { anchor = null; }
    try {
      if (anchor && typeof anchor.insertAdjacentHTML === "function") anchor.insertAdjacentHTML("beforebegin", html);
      else if (typeof host.insertAdjacentHTML === "function") host.insertAdjacentHTML("afterbegin", html);
      else return false;
    } catch (_) { return false; }
    // The card was rendered before the candle store decoded, so the chart row
    // still carries the not-ready placeholder. Candles are now mounted — drop it.
    try {
      const stale = host.querySelector(".sc-chart-off");
      if (stale && stale.parentNode) stale.parentNode.removeChild(stale);
    } catch (_) {}
    try { cv = scope.querySelector("canvas.rc-candles-cv"); } catch (_) { cv = null; }
    if (!cv) return false;
  }
  return paintMiniCandles(scope, r, o);
}
// initCandleStore() decodes the gzip payload asynchronously, so cards built
// during boot carry no candle block. When the store lands, fill in whatever is
// on screen — ONE pass, guarded, no observers and no animation loop. Cards whose
// symbol has no candles in the store simply stay without the block.
function fillVisibleMiniCandles() {
  if (typeof document === "undefined" || !document.getElementById) return 0;
  const rows = (function () { try { return allActiveRows(); } catch (_) { return []; } })();
  const rowFor = (sym) => (sym ? rows.find((x) => x.s === sym) : null);
  const symOf = (el, attr) => {
    if (!el || typeof el.getAttribute !== "function") return null;
    return el.getAttribute(attr) || (el.dataset ? el.dataset[attr === "data-symbol" ? "symbol" : "sym"] : null) || null;
  };
  let n = 0;
  const walk = (container, sel, attr) => {
    if (!container || typeof container.querySelectorAll !== "function") return;
    container.querySelectorAll(sel).forEach((el) => {
      const row = rowFor(symOf(el, attr));
      if (row && mountMiniCandles(el, row)) n += 1;
    });
  };
  ["cards-ep", "cards-ipo", "cards-pullback", "cards-squeeze"].forEach((id) => walk(document.getElementById(id), ".radar-card", "data-sym"));
  walk(document.getElementById("screen-s1"), ".s1-setup-card", "data-symbol");
  return n;
}

// ---------------------------------------------------------------- 6) badges (max 2)
// Guide §3.1 row 1 / §5.4: at most TWO badges on the face — priority NEW, then
// the single most important hazard. Everything else moves to the card's hover
// title (which is also where the plan's band verdict is explained).
// [payload key, chip text, own hover line, classes, registry key (A.1)]
const SC_HAZARD_LADDER = [
  ["T2T", "T2T", "trade-to-trade (BE series) — 100% compulsory delivery; cannot exit intraday", "badge-hazard badge-t2t", "badge-hazard-t2t"],
  ["CIRCUIT_LADDER", "CIR LADDER", "circuit ladder — exit-only: consecutive locked sessions on shrinking volume", "badge-hazard badge-circuit", "ladder"],
  ["CIRCUIT_2PCT", "2% BAND", "inferred 2% band tag; not verified exchange metadata or proof of an active lock. The current screening rule still refuses this tag.", "badge-hazard badge-circuit", "circuit-2pct"],
  ["ILLIQUID", "ILLIQ", "illiquid — high impact cost and exit risk", "badge-hazard badge-illiquid", "badge-hazard-illiquid"],
  ["LOW_LIQUIDITY", "THIN", "low liquidity — high impact cost and exit risk", "badge-hazard badge-illiquid", "thin-tag"],
];
function scHazardBadge(r) {
  const hz = (r && Array.isArray(r.hazards)) ? r.hazards : [];
  for (const [key, text, title, cls, copyKey] of SC_HAZARD_LADDER) {
    if (hz.indexOf(key) >= 0) return { text, title, cls, key, copyKey };
  }
  return null;
}
// Everything the face cannot carry, as hover lines (never a second badge row).
function scHoverLines(r, lv) {
  const out = [];
  if (r && r.confidence !== null && r.confidence !== undefined) {
    const f = (r.confFactors && typeof r.confFactors === "object")
      ? Object.entries(r.confFactors).map(([k, v]) => `${k}: ${v}`).join("; ") : "no factor breakdown";
    out.push(`confidence ${r.confidence} (${f})`);
  }
  if (r && r.epCatalyst) {
    out.push(`catalyst: ${r.epCatalyst.type || "event"}${r.epCatalyst.period ? " " + r.epCatalyst.period : ""}${r.epCatalyst.subject ? " — " + r.epCatalyst.subject : ""}`);
  }
  if (r && r.deliveryConf) out.push(`delivery ${r.deliveryConf === "DELIV+" ? "above" : "well below"} its 20-day average`);
  const setups = (r && Array.isArray(r.setups)) ? r.setups.filter(Boolean) : [];
  if (setups.length) out.push(`setups: ${setups.join(", ")}`);
  if (r && r.divergent) out.push("divergent: top-decile RS inside a bottom-quartile industry");
  if (r && r.accum) out.push(`accumulation: abnormal activity ${r.accum.streak} sessions in a row inside the forming base`);
  if (r && r.reactorSurge) out.push(`reactor ${r.reactor} (${r.reactorDir || "direction unresolved"}) — abnormal activity`);
  if (r && r.wideBase) out.push("base wider than 2.5× ADR — plan graded, sized down");
  if (r && r.survStage) out.push(`exchange surveillance: ${r.survStage}${r.survDate ? " (listed " + r.survDate + ")" : ""}`);
  if (r && r.ss) out.push("Strong Start (ss): gapped up and held the low");
  if (lv) {
    // The band verdict, in the plan's own words — from planStopBandCopy's tone,
    // worded without the word "risk" so the card face keeps its one-and-only
    // "risk" (the consequence line) even for hover text.
    try {
      const c = window.planStopBandCopy(lv);
      const tone = c ? c.tone : null;
      const adrTxt = (lv.stopAdr !== null && lv.stopAdr !== undefined) ? ` (${lv.stopAdr.toFixed(2)} ADR)` : "";
      if (tone === "ok") out.push(`stop inside the normal band${adrTxt} — sized at the full budget`);
      else if (tone === "caution") out.push(`wide stop${adrTxt} — sized down, and that is the plan's own verdict`);
      else if (tone === "refuse") out.push("the plan is refused — the reason is printed once, on the plan line");
      else if (lv.stopBand) out.push(`stop band: ${lv.stopBand}${adrTxt}`);
    } catch (_) { /* levels.js not loaded */ }
  }
  if (r && r.planNote) out.push(`plan note: ${r.planNote}`);
  return out;
}

// ---------------------------------------------------------------- 7) the rows
function scRankText(rank) {
  const n = Number(rank);
  if (!isFinite(n) || n <= 0) return "";
  return String(Math.round(n)).padStart(2, "0");
}
// Row 1 — header: rank (position in THIS list) · symbol · price · change · lights · ≤2 badges

// §6.2 Setups family glyph (visual stamp; maps planFamily/setups → EP/IPO/PB/SQ)
function scFamilyKey(r) {
  const setups = (r && Array.isArray(r.setups)) ? r.setups.map((s) => String(s || "").toUpperCase()) : [];
  const fam = String((r && (r.planFamily || r.patternName)) || "").toUpperCase();
  const blob = setups.join(" ") + " " + fam;
  if (/\bIPO\b/.test(blob) || blob.indexOf("IPO_") >= 0) return "IPO";
  if (blob.indexOf("SQUEEZE") >= 0) return "SQ";
  if (blob.indexOf("PULLBACK") >= 0 || blob.indexOf("MA_PULLBACK") >= 0 || blob.indexOf("MA_RECLAIM") >= 0 || blob.indexOf("AVWAP") >= 0 || blob.indexOf("UNDERCUT") >= 0) return "PB";
  /* CARD-04. EP is an EVENT claim and needs evidence that an event happened.
       FLAT_BASE, BASE_ON_BASE, HVC and REACTOR are price-structure / activity
       descriptions, so folding them into EP asserted a news-backed event the row
       never carried. They now get their own keys, and an unrecognised shape falls
       back to SETUP instead of inheriting an event identity. */
    /* Match EP as a token in either position: a bare EP, an EP_-prefixed or
       -EP-suffixed compound. `\b` is wrong here because `_` is a word
       character, so `/\bEP\b/` cannot see the EP in EP_DELAYED (caught by
       test_card04_family_identity.cjs). The negative lookaround keeps DEEP,
       SWEEP and KEEP out. */
    const hasEventEvidence = /(?:^|[^A-Z0-9])EP(?:_|$)|_EP(?:_|$|[^A-Z0-9])/.test(blob);
    if (hasEventEvidence) return "EP";
    if (blob.indexOf("VCP") >= 0) return "VCP";
    if (blob.indexOf("BASE_ON_BASE") >= 0 || blob.indexOf("FLAT_BASE") >= 0 || blob.indexOf("HVC") >= 0 || blob.indexOf("HANDLE") >= 0) return "BASE";
    if (blob.indexOf("REACTOR") >= 0) return "ACT";
    if (setups.length) return "SX";
    return null;
  }
function scFamilyGlyphHtml(r) {
  const k = scFamilyKey(r);
  if (!k) return "";
  /* CARD-04: each key states its own evidence type, so a structure tag is never
       read as an event. "News event: not verified" stays visible rather than being
       implied by an EP badge. */
    const LABEL = {
      PB: "PULLBACK", SQ: "SQUEEZE", SX: "SETUP",
      VCP: "VCP — price drops get smaller", BASE: "BASE — price structure", ACT: "ACTIVITY — traded value",
      EP: "EP — response to an evidenced event", IPO: "IPO — new listing",
    };
    const label = LABEL[k] || k;
  return `<span class="sc-fam-glyph sc-fam-${k.toLowerCase()}" title="${scEsc("setup family: " + label)}" data-fam="${scEsc(k)}"${scCopyMark("sc-fam-glyph")}>${scEsc(k)}</span>`;
}

function scHeaderRow(r, o) {
  const rankTxt = scRankText(o.rank);
  const pxTxt = (r.px !== null && r.px !== undefined && isFinite(r.px))
    ? `₹${Number(r.px).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "₹—";
  const up = !(r.c < 0);
  const chgTxt = (r.c !== null && r.c !== undefined && isFinite(r.c))
    ? `${up ? "+" : ""}${Number(r.c).toFixed(2)}%` : "—";
  const badges = [];
  if (r.isNew) {
    badges.push(`<span class="badge badge-new" title="new setup detected tonight — first session on the shortlist"${scCopyMark("badge-new")}>NEW · d1</span>`);
  } else if (r.setupAge) {
    badges.push(`<span class="badge badge-age" title="carried-over setup — day ${r.setupAge} on the shortlist"${scCopyMark("badge-age")}>d${r.setupAge}</span>`);
  }
  const hz = scHazardBadge(r);
  if (hz) badges.push(`<span class="badge ${hz.cls}" title="${scEsc(hz.title)}"${scCopyMark(hz.copyKey || "hazards")}>${hz.text}</span>`);
  const badgeHtml = badges.slice(0, 2).join("");
  const symTitle = r.ss ? "Strong Start (ss flag) — gapped up and held the low" : `last close ${pxTxt}`;
  const symKey = r.ss ? "ss" : "rc-px";
  return `<div class="sc-row sc-head radar-card-top">` +
    (rankTxt ? `<span class="rc-rank num" title="rank ${Number(o.rank)} in this list (not a universe rank)"${scCopyMark("rc-rank")}>${rankTxt}</span>` : "") +
    `<span class="radar-card-sym sc-sym" title="${scEsc(symTitle)}"${scCopyMark(symKey)}>${scEsc(r.s)}</span>` +
    scFamilyGlyphHtml(r) +
    `<span class="rc-px num" title="last close"${scCopyMark("rc-px")}>${pxTxt}</span>` +
    `<span class="radar-card-chg sc-chg d-val num ${up ? "up" : "down"}" title="change on the day"${scCopyMark("rc-chg")}><span class="rc-glyph" aria-hidden="true">${up ? "▲" : "▼"}</span>${chgTxt}</span>` +
    `<span class="sc-lights lights"${scCopyMark("tl-lights")}>${makeTrafficLights(r)}</span>` +
    `<span class="sc-badges badges">${badgeHtml}</span>` +
  `</div>`;
}
// Row 2 — context: industry · theme rank + arrow · patternName (11px, one line)
function scContextRow(r, lv, o) {
  const w = (function () { try { return SC_IS_BEGINNER((o && o.mode) || scMode()); } catch (_) { return false; } })();
  const ind = r.sub || r.ind || "industry not in this row";
  let themeHtml = `<span class="sc-theme sc-theme-none" title="no theme context for this row"${scCopyMark("sc-theme")}>theme —</span>`;
  let t = null;
  try { if (typeof getThemeContext === "function") t = getThemeContext(r); } catch (_) { t = null; }
  if (t) {
    const delta = t.rankDelta5d;
    const arrow = (delta > 0 || t.stateToken === "ACCEL") ? "▲" : ((delta < 0 || t.stateToken === "FADE" || t.stateToken === "DETER") ? "▼" : "•");
    const arrowClass = arrow === "▲" ? "up" : (arrow === "▼" ? "down" : "muted");
    const token = t.stateToken || "—";
    // A5: the token itself (`ACCEL`) is jargon — the words voice says the reading.
    const tokenHtml = w
      ? ((t.stateToken === "ACCEL" || delta > 0) ? ` <span class="sc-token token-up">improving</span>` : ((t.stateToken === "FADE" || t.stateToken === "DETER" || delta < 0) ? ` <span class="sc-token token-down">fading</span>` : ` <span class="sc-token token-flat">flat</span>`))
      : (token && token !== "—" ? ` <span class="sc-token token-${String(token).toLowerCase()}">${token}</span>` : "");
    themeHtml = `<span class="sc-theme" title="theme rank ${t.rankRs63 || "—"} by 63-session RS, ${token}${delta !== null && delta !== undefined ? `, moved ${delta} places in 5 sessions` : ""}"${scCopyMark("sc-theme")}>` +
      `<span class="rc-tc-arrow ${arrowClass}" aria-hidden="true">${arrow}</span> ${w ? "industry ranked" : "theme"} #${t.rankRs63 || "—"}` +
      tokenHtml + `</span>`;
  }
  const pattern = (lv && lv.pattern) ? lv.pattern : (r.patternName || (r.planFamily ? r.planFamily : "pattern not in this row"));
  return `<div class="rc-ctx-line rc-sub-line rc-theme-line sc-ctx" title="${scEsc("one line per context: industry · theme rank + rotation · the chart pattern the plan comes from")}">` +
    `<span class="rc-ctx-ind"${scCopyMark("ctx-line")}>${scEsc(ind)}</span>` +
    `<span class="rc-ctx-dot" aria-hidden="true">•</span>${themeHtml}` +
    `<span class="rc-ctx-dot" aria-hidden="true">•</span><span class="sc-pattern" title="${scEsc(pattern)}"${scCopyMark("sc-pattern")}>${scEsc(pattern)}</span>` +
  `</div>`;
}
// Row 3 — catalyst status + delivery flag, only when present
function scCatalystRow(r) {
  const parts = [];
  if (r.epCatalyst) {
    const c = r.epCatalyst;
    const kind = c.type === "RESULTS" ? `results ${c.period || "Q"}`
      : c.type === "DELAYED_RESULTS" ? `results filed +${c.age}D`
      : c.type === "UNVERIFIED" ? "status unverified · volume/momentum surge tag"
      : c.type === "ESTIMATED_AHEAD" ? `results estimated ahead${c.period ? " " + c.period : ""}`
      : (c.type || "event");
    parts.push(`<span class="sc-cat sc-cat-${String(c.type || "event").toLowerCase()}" title="${scEsc(c.subject || kind)}"${scCopyMark("sc-catalyst")}>catalyst: ${scEsc(kind)}</span>`);
  }
  if (r.deliveryConf) {
    const plus = r.deliveryConf === "DELIV+";
    parts.push(`<span class="sc-deliv ${plus ? "deliv-plus" : "deliv-minus"}" title="delivery ratio ${plus ? "above" : "well below"} its 20-day average"${scCopyMark("sc-delivery")}>delivery ${plus ? "strong" : "weak"}</span>`);
  }
  if (!parts.length) return "";
  return `<div class="sc-row sc-catalyst">${parts.join(`<span class="rc-ctx-dot" aria-hidden="true">•</span>`)}</div>`;
}
// Row 4 — chart: 40 real candles + dashed trigger/stop, then the row's own
// stats (RS / rVol / ADR / ADTV) with words for the Beginner voice.
function scStatsHtml(r, o) {
  const words = SC_IS_BEGINNER((o && o.mode) || scMode());
  const cells = [];
  const rs = scNum(r.rs63Pctile);
  cells.push(rs === null
    ? { t: "RS63 —", title: "63-session return percentile not in this row", key: "sc-stat-rs63" }
    : { t: words ? `top ${Math.max(1, Math.round(rs))}%` : `RS63 percentile ${Math.max(1, Math.round(rs))}`,
        title: `63-session return percentile ${rs} — the ${Math.max(1, Math.round(rs))}${words ? "th percentile" : "th of 100"} (higher = stronger; same figure the drawer prints as "Top ${rs}%")`, key: "sc-stat-rs63" });
  const rv = scNum(r.rvol20);
  cells.push(rv === null
    ? { t: "rVol —", title: "20-day volume ratio not in this row", key: "sc-stat-rvol20" }
    : { t: words ? `${rv.toFixed(0)}× volume` : `rVol ${rv.toFixed(1)}× (20-day ratio)`, title: `20-day volume ratio ${rv}×`, key: "sc-stat-rvol20" });
  /* CARD-07. Verified producer definitions: adr20 is the average DAILY
     high-to-low range; atrp20 is ATR(20) as a percent of price - a smoothed
     true-range average, a DIFFERENT quantity. Substituting one for the other and
     still printing "average daily range" asserted a metric identity that is
     false. So a true ADR is labelled ADR, and the ATR-derived stand-in is
     labelled as what it actually is. No trading arithmetic changes here. */
  const adrTrue = scNum(r.adr20);
  const adrProxy = scNum(r.atrp20);
  const adr = adrTrue !== null ? adrTrue : adrProxy;
  cells.push(adr === null
    ? { t: "ADR —", title: "20-day ADR not in this row (neither adr20 nor atrp20 present)", key: "sc-stat-adr20" }
    : (adrTrue !== null
      ? { t: words ? `swings ${adr.toFixed(1)}%/day` : `ADR ${adr.toFixed(1)}% (daily range)`,
          title: `20-day average daily range ${adr}% of price`, key: "sc-stat-adr20" }
      : { t: words ? `swings ${adr.toFixed(1)}%/day` : `ATR ${adr.toFixed(1)}% (20-day, of price)`,
          title: `Average True Range over 20 days, ${adr}% of price. This is a smoothed true-range average, NOT the average daily high-to-low range: ADR was not computed for this row, so it stands in as a range measure only.`,
          key: "sc-stat-atrp20" }));
  const adtv = scNum(r.adtvCr);
  cells.push(adtv === null
    ? { t: "ADTV —", title: "20-day ADTV not in this row", key: "sc-stat-adtv20" }
    : { t: words ? `${scAdtv(adtv)} traded` : `ADTV ${scAdtv(adtv)} (20-day average)`, title: `20-day average daily turnover ${scAdtv(adtv)}`, key: "sc-stat-adtv20" });
  // M4 (addendum §2): the reward the plan promises, in the row's own stats —
  // "target ₹326.0 · 2.1R" (or "no target — none published"). Plan-less rows
  // keep the strip as-is: their missing plan is stated once, on the plan line.
  let lvReward = null;
  try { lvReward = scLevels(r); } catch (_) { lvReward = null; }
  if (lvReward) cells.push({ html: scRewardHtml(lvReward) });
  return `<div class="sc-stats">` + cells.map((c) =>
    c.html
      ? `<span class="sc-stat sc-stat-rw">${c.html}</span>`
      : `<span class="sc-stat num" title="${scEsc(c.title)}"${scCopyMark(c.key)}>${scEsc(c.t)}</span>`).join("") + `</div>`;
}
function scChartRow(r, plan, o) {
  const p = plan || g1PlanFor(r);
  const candles = p.ok ? makeMiniCandles(r, p, { height: o.height || MINI_CANDLES_H }) : "";
  // The reason is printed ONCE per card: when the plan is withheld the chart row
  // points at the plan line instead of repeating the sentence (guide §3.2).
  // "no candle history" is a claim about the session's candle store — only make
  // it once the store has decoded. Before that the row is merely waiting for the
  // block the store-ready pass mounts (mountMiniCandles drops this line).
  const storeReady = (typeof window !== "undefined") && !!window.CANDLE_STORE;
  const noChart = !p.ok
    ? `<div class="sc-chart sc-chart-off" title="${scEsc(MINI_GAP_POINTER)}"${scCopyMark("sc-chart-off")}>no chart — ${scEsc(MINI_GAP_POINTER)}</div>`
    : (storeReady
        ? `<div class="sc-chart sc-chart-off" title="${scEsc("no candle history for this symbol in this session's store — the chart is omitted, never drawn from filler")}"${scCopyMark("sc-chart-off")}>no chart — no candle history for this symbol in this session's store</div>`
        : `<div class="sc-chart sc-chart-off" title="${scEsc("the session's candle store decodes once at boot — this row is filled in when it lands")}"${scCopyMark("sc-chart-off")}>chart pending — the session's candle store has not decoded yet</div>`);
  return `<div class="sc-row sc-chart-row">` + (candles || noChart) + scStatsHtml(r, o) + `</div>`;
}
// Rows 5–7 — the plan block. entryState changes them:
//   at            → strip + consequence + why
//   extended/chase→ same three, the strip re-planned from the current price, with
//                   the entry state flagged and the re-planned entry named
//   wait          → ONE line: "extended +x ADR — wait for a pullback or new base ·
//                   re-arms above ₹Z" (rows 5–7 replaced, guide §3.1)
//   refused/none  → ONE line carrying planRefusalReason()/planNote (§3.2)
// P3-61 §2.4: the R-ladder row — shown on EVERY card with a plan, including
// when the target is null. R multiples are computed from the entry and stop
// actually planned and are always defined; the named target is a reference,
// not the promise. ONE implementation (levels.js planLadderLine).
function scLadderHtml(lv) {
  if (!lv || typeof window.planLadderLine !== "function") return "";
  let line = "";
  try { line = window.planLadderLine(lv); } catch (_) { line = ""; }
  if (!line) return "";
  return `<div class="sc-ladder num" title="${scEsc("the R-ladder: 1R/2R/3R from the entry and stop actually planned — always defined; 'first overhead' is the distance to the first resistance in R, even when a farther target wins")}"${scCopyMark("sc-ladder")}>${scEsc(line)}</div>`;
}
function scPlanBlock(r, plan, o) {
  const p = plan || g1PlanFor(r);
  const words = SC_IS_BEGINNER(o.mode || scMode());
  if (!p.ok) {
    return `<div class="sc-plan sc-plan-none" title="${scEsc("no plan for this row — nothing is invented, so the plan block carries its reason")}"${scCopyMark("sc-plan-none")}>${scEsc(scNoPlanLine(r, p.why))}</div>`;
  }
  const lv = p.lv;
  if (lv.stopBand === "refuse") {
    let reason = "plan refused by the stop bands";
    try { reason = window.planRefusalReason(lv); } catch (_) { /* levels.js not loaded */ }
    return `<div class="sc-plan sc-plan-none" title="${scEsc("the plan was refused — the reason is the plan's own (§2.5)")}"${scCopyMark("sc-plan-none")}>no plan — ${scEsc(reason)}</div>`;
  }
  if (lv.entryState === "wait") {
    const past = (lv.distAdr !== null && lv.distAdr !== undefined) ? Math.abs(lv.distAdr).toFixed(1) : "—";
    // P3-85: the re-arm level must be UN-CROSSED relative to tonight's close —
    // the pivot itself is behind the market on every `wait` row.
    const buy = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lv) : null;
    const rearmTxt = (buy && buy.kind === "re-arm") ? `re-arms above ₹${(typeof window.planPriceFmt === "function" ? window.planPriceFmt(buy.level) : buy.level.toFixed(1))}`
      : `nothing un-crossed sits above the close — wait for a new base`;
    // M5: the distance is stated in words — never a signed number.
    const waitWords = `${past} ADR above the trigger`;
    // P3-84: the wait card carries the reward line too — its target is the most
    // likely one to have been passed (the name ran past the chase band), so the
    // card must state that, not omit the target entirely.
    const waitReward = `<div class="sc-reward-line" title="${scEsc("the plan's reward: the published target and the R:R it buys at the entry actually planned")}">${scRewardHtml(lv)}</div>`;
    return `<div class="sc-plan sc-plan-wait" title="${scEsc(`price is ${waitWords} — past the family's chase band, so the plan waits for a pullback or a new base; ${rearmTxt}`)}"${scCopyMark("sc-plan-wait")}>` +
      `extended · ${waitWords} — wait for a pullback or new base · ${rearmTxt}</div>` + waitReward + scLadderHtml(lv);
  }
  const strip = makeG1Strip(r, p, { mode: o.mode, forceWords: words, compact: o.compact, height: o.stripHeight });
  const cl = makeConsequenceLines(r, p, { compact: o.compact });
  // M5: ONE distance sentence for this card — from the helper, so the strip, the
  // entry flag and the wait line can never disagree about the direction.
  const distWords = (typeof window.planDistanceWords === "function") ? window.planDistanceWords(lv) : "—";
  // M4: the expanded card carries the reward too (the row's stats carry it as well).
  const rewardLine = `<div class="sc-reward-line" title="${scEsc("the plan's reward: the published target and the R:R it buys at the entry actually planned")}">${scRewardHtml(lv)}</div>`;
  const stateFlag = (lv.entryState === "extended" || lv.entryState === "chase")
    ? `<div class="sc-entry-flag" title="${scEsc(`${distWords} — the plan is re-planned from the current price; the stop stays structural`)}"${scCopyMark("sc-entry-flag")}>entry ${lv.entryState} — re-planned from ₹${lv.entryPrice.toFixed(1)}</div>`
    : "";
  return `<div class="sc-plan">${strip}${cl.conseq}${cl.why}${rewardLine}${scLadderHtml(lv)}${stateFlag}</div>`;
}
// Row 8 — meters
function scMetersRow(r, plan, o) {
  const p = plan || g1PlanFor(r);
  const metersPlan = p.ok ? p : { ok: false, why: MINI_GAP_POINTER };
  return makeWordMeters(r, metersPlan, { mode: o.mode, compact: o.compact });
}
// Row 9 — actions: Watch · Act · Skip · expand chart (28px high, CSS)
function scActionsRow(r, o) {
  return `<div class="sc-row sc-actions">` +
    `<button type="button" class="sc-btn sc-btn-watch" data-act="watch" title="add this symbol to the watchlist (same list as the chart workspace)"${scCopyMark("sc-btn-watch")}>Watch</button>` +
    `<button type="button" class="sc-btn sc-btn-act" data-act="act" title="open the full trade plan and chart"${scCopyMark("sc-btn-act")}>Act</button>` +
    `<button type="button" class="sc-btn sc-btn-skip" data-act="skip" title="hide this card for the rest of the session (nothing is deleted)"${scCopyMark("sc-btn-skip")}>Skip</button>` +
    `<button type="button" class="sc-btn sc-btn-expand" data-act="expand" title="expand the chart"${scCopyMark("sc-btn-expand")}>expand chart ▸</button>` +
  `</div>`;
}

// ---------------------------------------------------------------- 8) the component
// ONE function for the Pro radar and the Beginner lists (guide §3.1): the row
// order and the layout never change between modes — only the voice (words vs
// numbers) does, which keeps the two modes within the ±4px height budget.
// opts: {mode:'pro'|'beginner', density:'sm'|'md'|'lg', rank:N, compact:bool}
function renderStockCard(row, opts) {
  const o = opts || {};
  const r = row || {};
  const mode = scMode(o);
  const density = o.density || (scState().density) || "lg";
  const plan = g1PlanFor(r);
  const lv = plan.ok ? plan.lv : null;
  const hover = scHoverLines(r, lv);
  const title = hover.length ? hover.join(" · ") : `${r.s || "row"} — nothing else recorded in this row`;
  const html = `<div class="sc-body sc-mode-${mode} sc-density-${density}" data-mode="${mode}" title="${scEsc(title)}">` +
    scHeaderRow(r, o) +
    scContextRow(r, lv, o) +
    scCatalystRow(r) +
    scChartRow(r, plan, o) +
    scPlanBlock(r, plan, o) +
    scMetersRow(r, plan, o) +
    scActionsRow(r, o) +
  `</div>`;
  return SC_IS_BEGINNER(mode) ? scWordsScrubHtml(html) : html;
}

// ---------------------------------------------------------------- 9) actions + element
// Skip is session-scoped: the card hides for this page load and comes back on
// the next one. Nothing is written to the data or to a server.
const SC_SKIPPED = (typeof window !== "undefined" && window.SC_SKIPPED) ? window.SC_SKIPPED : new Set();
function scToggleWatch(sym) {
  const s = scState();
  if (!sym) return false;
  if (!Array.isArray(s.watchlist)) s.watchlist = [];
  const i = s.watchlist.indexOf(sym);
  if (i >= 0) s.watchlist.splice(i, 1); else s.watchlist.push(sym);
  try { localStorage.setItem("satmaps_watchlist", JSON.stringify(s.watchlist)); } catch (_) { /* private mode */ }
  return s.watchlist.indexOf(sym) >= 0;
}
function scWireActions(el, r, o) {
  if (!el || typeof el.querySelectorAll !== "function") return;
  const buttons = el.querySelectorAll(".sc-btn");
  if (!buttons || typeof buttons.forEach !== "function") return;
  buttons.forEach((b) => {
    if (!b || typeof b.addEventListener !== "function") return;
    b.addEventListener("click", (ev) => {
      if (ev && ev.stopPropagation) ev.stopPropagation();
      const act = b.getAttribute("data-act");
      if (act === "watch") {
        const on = scToggleWatch(r.s);
        b.classList.toggle("on", on);
        b.textContent = on ? "Watching" : "Watch";
      } else if (act === "act") {
        try { if (typeof openDrawer === "function") openDrawer(r.s); } catch (_) { /* no drawer in this sandbox */ }
      } else if (act === "skip") {
        SC_SKIPPED.add(r.s);
        el.classList.add("sc-skipped");
        el.style.display = "none";
      } else if (act === "expand") {
        // §7.1: the mini-chart grows into the full chart — the canvas grows, the
        // candles stay the same candles (the mini canvas and the workspace both
        // draw getStockCandles(r), so the overlay animates the frame, never the data).
        try {
          if (typeof openChartFromMini === "function") openChartFromMini(el, r.s);
          else if (typeof openChartWorkspace === "function") openChartWorkspace(r.s);
        } catch (_) { /* no workspace here */ }
      }
      // §7.2 ripple on Watch / Act / Skip (expanding circle from the click point,
      // 400ms, 12% opacity) — LAST, because the Watch label swap above writes
      // textContent, which would wipe a ripple span appended before it. motion.js
      // owns the geometry and skips the whole effect under reduced motion.
      if (act === "watch" || act === "act" || act === "skip") {
        try {
          const M = (typeof window !== "undefined") ? window.SatMapsMotion : null;
          if (M && typeof M.rippleAt === "function") M.rippleAt(b, ev.clientX, ev.clientY);
        } catch (_) { /* ripple is never fatal */ }
      }
    });
  });
  const watched = Array.isArray(scState().watchlist) && scState().watchlist.indexOf(r.s) >= 0;
  const wb = el.querySelector(".sc-btn-watch");
  if (wb) { wb.classList.toggle("on", watched); wb.textContent = watched ? "Watching" : "Watch"; }
}
// The radar grid's element: the same rows, plus the host attributes the grid
// relies on (data-sym, tabindex) and the action buttons wired.

// §6.2 Setups row hover expands the mini-chart (re-paint; reduced-motion snaps).
const SC_MINI_EXPAND_H = 110;
function scWireMiniExpand(el, r) {
  if (!el || !r) return;
  const wrap = el.querySelector(".rc-candles-wrap");
  if (!wrap) return;
  if (el.dataset.miniExpandWired === "1") return;
  el.dataset.miniExpandWired = "1";
  const reduce = (() => { try { return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches); } catch (_) { return false; } })();
  const paint = (h) => {
    try { paintMiniCandles(el, r, { height: h }); } catch (_) {}
  };
  el.addEventListener("mouseenter", () => {
    el.classList.add("sc-chart-exp");
    paint(SC_MINI_EXPAND_H);
  });
  el.addEventListener("mouseleave", () => {
    el.classList.remove("sc-chart-exp");
    paint(MINI_CANDLES_H);
  });
  el.addEventListener("focusin", () => {
    el.classList.add("sc-chart-exp");
    paint(SC_MINI_EXPAND_H);
  });
  el.addEventListener("focusout", () => {
    if (el.contains(document.activeElement)) return;
    el.classList.remove("sc-chart-exp");
    paint(MINI_CANDLES_H);
  });
  if (reduce) {
    // still expands, but CSS transition is killed by reduced-motion rules
  }
}

function makeStockCardEl(row, opts) {
  const o = opts || {};
  const r = row || {};
  const el = document.createElement("div");
  el.className = "radar-card sc-card";
  el.tabIndex = 0;
  el.setAttribute("data-sym", r.s);
  const s = scState();
  // A2 (uplift 2026-09-23): the `.dimmed` state is DELETED. No element on the
  // Setups screen may use opacity < 1 as a status signal — a name that is too
  // thin to trade is HIDDEN (liqMode 'hide') or named in words, never greyed.
  void s;
  if (r.setups && r.setups.length) el.setAttribute("data-family", r.setups[0]);
  el.innerHTML = renderStockCard(r, o);
  try { scWireActions(el, r, o); } catch (_) { /* actions are never fatal */ }
  try { scWireMiniExpand(el, r); } catch (_) { /* expand is never fatal */ }
  try { if (typeof paintMiniCandles === "function") paintMiniCandles(el, r); } catch (_) {}
  if (SC_SKIPPED.has(r.s)) { el.classList.add("sc-skipped"); el.style.display = "none"; }
  return el;
}

// ---------------------------------------------------------------- 10) M6 label pass
// The addendum's DMCC/MEESHO capture read "past triggerstop 1.1 ADR": the strip's
// left (distance) and right (stop width) labels are anchored to opposite ends of
// the SVG and collided on narrow cards. Rule (addendum §2/M6): when
// left.right + 8 > right.left, the right label drops to a SECOND LINE
// (sc-geo-stack) and the SVG grows by one 12px line — measured on the live rects,
// because the label widths depend on the actual font, so nothing is estimated.
// Idempotent (a wider card puts the label back), and every failure is silent:
// an unfixable strip is exactly the strip that shipped before this fix.
function scGeomFixEl(el) {
  if (!el || typeof el.querySelectorAll !== "function") return 0;
  const strips = (el.classList && el.classList.contains("sc-geo"))
    ? [el] : Array.from(el.querySelectorAll(".sc-geo"));
  let changed = 0;
  strips.forEach((strip) => {
    const left = strip.querySelector(".sc-geo-l");
    const right = strip.querySelector(".sc-geo-r");
    // .sc-geo is the strip's <svg> itself (so the audit's `.sc-geo *` set is the
    // label/marker siblings, never the svg containing its own children).
    const svg = (strip.tagName && String(strip.tagName).toLowerCase() === "svg") ? strip : strip.querySelector("svg");
    if (!left || !right || !svg) return;              // the withheld-strip variant: one note, no labels
    const lr = left.getBoundingClientRect();
    const rr = right.getBoundingClientRect();
    if (!(lr.width > 0 && rr.width > 0)) return;      // not laid out yet — measure later, never guess
    const stacked = strip.classList.contains("sc-geo-stack");
    const collides = lr.right + 8 > rr.left;
    // 14px, not 12: the 11px font's own box (ascent+descent) is ~12.5px, so a
    // 12px line leaves the stacked pair touching by ~1px (measured 1.7px²).
    const STACK_DY = 14;
    if (!stacked && collides) {
      right.setAttribute("y", String(Number(right.getAttribute("y") || 0) + STACK_DY));
      svg.setAttribute("height", String(Number(svg.getAttribute("height") || 0) + STACK_DY));
      strip.classList.add("sc-geo-stack");
      changed++;
    } else if (stacked && !collides) {
      right.setAttribute("y", String(Number(right.getAttribute("y") || 0) - STACK_DY));
      svg.setAttribute("height", String(Math.max(0, Number(svg.getAttribute("height") || 0) - STACK_DY)));
      strip.classList.remove("sc-geo-stack");
      changed++;
    }
  });
  return changed;
}
function scGeomFixAll() {
  if (typeof document === "undefined" || !document.body) return 0;
  return scGeomFixEl(document.body);
}
// The pass runs when a strip MOUNTS (the radar grid, the beginner lists and the
// drawer all mount cards at different moments) — a targeted MutationObserver
// plus a BOUNDED settle schedule (a mount can be measured before the webfont
// settles, so the first frames alone are not enough; four passes, then the
// observer keeps watching for later mounts). Only a mutation that adds an
// .sc-geo element (or an ancestor of one) schedules a measurement pass — never a
// running loop. Guarded off in the Node harnesses, where there is no document.
if (typeof window !== "undefined" && typeof document !== "undefined" && typeof MutationObserver === "function") {
  let scGeomQueued = false;
  const scGeomSchedule = () => {
    if (scGeomQueued) return;
    scGeomQueued = true;
    const run = () => { scGeomQueued = false; try { scGeomFixAll(); } catch (_) { /* never fatal */ } };
    if (typeof requestAnimationFrame === "function") requestAnimationFrame(run);
    else setTimeout(run, 16);
  };
  const scGeomIsStrip = (n) => {
    if (!n || n.nodeType !== 1) return false;
    if (n.classList && n.classList.contains("sc-geo")) return true;
    return !!(n.querySelector && n.querySelector(".sc-geo"));
  };
  try {
    const mo = new MutationObserver((records) => {
      for (let i = 0; i < records.length; i++) {
        const added = records[i].addedNodes;
        for (let j = 0; added && j < added.length; j++) {
          if (scGeomIsStrip(added[j])) { scGeomSchedule(); return; }
        }
      }
    });
    const start = () => {
      try { mo.observe(document.body, { childList: true, subtree: true }); } catch (_) { /* no observer */ }
      scGeomSchedule();
      [400, 1200, 2400].forEach((ms) => { try { setTimeout(scGeomSchedule, ms); } catch (_) {} });
      try {
        if (document.fonts && document.fonts.ready && typeof document.fonts.ready.then === "function") {
          document.fonts.ready.then(scGeomSchedule);
        }
      } catch (_) { /* no FontFaceSet */ }
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
    else start();
  } catch (_) { /* no observer — the labels keep their single-line layout */ }
}

/* ============================================================================
   P1-09 … P1-12 — the Unidesk ONE-LINE ROW (addendum §3.1–§3.4; uplift A7/P3-03)
   ============================================================================
   The radar's list item is ONE line, fixed columns, full width — the structure
   of unidesk_terminal/src/components/widgets/CandidateCard.tsx:65-260, drawn
   with the SatMaps dark tokens:

     #  column      width   content
     1  rank        28px    "01" — the position in THIS list
     2  identity    160px   4 lines: SYMBOL ₹px + dN · industry · theme word +
                            arrow · patternName
     3  sparkline   104x40  40 real candles + the dashed trigger; y-range from
                            the CANDLES only (C6) — a stop outside the window
                            is a 4px edge arrow labelled `stop ↓`
     4  strength    128px   RS 72 · RV 1.2x
     5  distance    64px    4.9% ↑ above / 2.1% ↓ below the trigger (M5: words,
                            never a signed number)
     6  ADR         56px    4.4%
     7  cleanliness 92px    4 segments + Clean/Fair/Loose
     8  stop room   92px    4 segments + 2.6 ADR (M2: entry→stop, always ≥ 0)
     9  reward      56px    2.1R · 0.7R ! · —
     10 quality     auto    Q 64@75%
     11 status      right   ONE chip: WATCH / ACT / LOW LIQ / REFUSE / WAIT

   P3-03 (a) THE GRADE CHIP — `A · 3%` / `B · 2%` / `C · 1%` sits leftmost
   after the rank. The aggressive-profile grading (design/
   AGGRESSIVE_PROFILE_SPEC_2026-09-23.md) is NOT built, so crGrade() returns ""
   and NO chip is rendered — never a placeholder (uplift §Risks). The hook: a
   graded row carries `row.grade` ({letter, riskPct} or a bare letter) and the
   chip renders itself; the CSS side is `.cand-row.has-grade` (documented in
   ui/css/app.css). Nothing else has to change when the grading ships.

   P3-03 (b) THE EXPANDED VARIANT — candRowSetExpanded(el, row, true) mounts the
   full card below the row. The Part A buckets do not exist yet, so the radar
   renders every row collapsed today; when READY/ALMOST land, a READY row is
   built with `{expanded:true}` (or the setter is called right after mount) and
   gets the A4 sentence + mini chart, while ALMOST rows stay one line.

   WHAT LIVES WHERE (P1-10): the ROW carries no consequence line, no `Why N sh`
   line, no management line, no flags and no Watch/Act/Skip. Those — and the
   chart (120 bars once P1-16 lands; 40 today) — appear ONLY in the expanded
   card, which is the existing full component (renderStockCard via
   makeStockCardEl) so there is exactly ONE card implementation.

   P1-12 THE BEGINNER ROW is the same component in the word voice: columns 4–10
   render words (col 4 `Top 29% · quiet volume`, col 5 `just above` / `needs
   +2%`, col 8 `roomy`, col 9 `reward 2.1× risk`), the row height is identical
   (±4px) because the grid and the line heights are the same, and the meter
   labels (col 7 cleanliness, col 8 stop room) carry NO digits.
   ========================================================================== */
const CR_ROW_H = 76;          // addendum §3.1: 76px (±4)
const CR_SPARK_W = 104;       // col 3, css px (backing store = ×DPR)
const CR_SPARK_H = 40;
const CR_SPARK_MAX = 40;      // "40 real candles" — the card's mini chart keeps its own 40
const CR_SEG_TOTAL = 4;       // four segments on BOTH meters (§3.1 cols 7/8)

// ── P3-03 (a): the grade chip (documented hook — never a placeholder) ───────
function crGrade(row) {
  const g = (row && row.grade) ? row.grade : null;
  if (!g) return "";                                   // grading not built → NO chip
  const letter = (typeof g === "string") ? g : g.letter;
  if (!letter) return "";
  const pct = (typeof g === "object" && g && g.riskPct !== null && g.riskPct !== undefined) ? g.riskPct : null;
  const txt = pct !== null ? `${letter} · ${pct}%` : String(letter);
  return `<span class="cr-grade"${scCopyAttr("cr-grade", String(letter))}>${scEsc(txt)}</span>`;
}

// ── col 11: the ONE status chip ─────────────────────────────────────────────
// Precedence, fixed: REFUSE (no plan, or the plan refused its own bands) →
// LOW LIQ (the ADTV cap binds) → WAIT (past the chase band) → ACT (at the
// trigger) → WATCH (a plan, but not at the trigger yet). The hover carries the
// reason the row got that word.
function crStatus(row, lv) {
  if (!lv) return { text: "REFUSE", cls: "cr-st-refuse", why: "no plan for this row — nothing is sized, so nothing is actionable" };
  if (lv.stopBand === "refuse") return { text: "REFUSE", cls: "cr-st-refuse", why: lv.refuseReason || "the plan refused its own stop bands" };
  if (lv.binding === "liquidity") return { text: "LOW LIQ", cls: "cr-st-lowliq", why: "the ADTV cap binds — the size is capped by how much the stock actually trades" };
  if (lv.entryState === "wait") return { text: "WAIT", cls: "cr-st-wait", why: "price is past the chase band — the plan waits for a pullback or a new base" };
  if (lv.entryState === "below") return { text: "WATCH", cls: "cr-st-watch", why: "price is below the trigger — it needs to rise before it can be bought" };
  if (lv.entryState === "at") return { text: "ACT", cls: "cr-st-act", why: "price is at the trigger — the plan is live" };
  return { text: "WATCH", cls: "cr-st-watch", why: "a plan exists but the entry is not at the trigger yet" };
}

// ── cols 4–6: the numbers (Pro) / the words (Beginner) ──────────────────────
function crStrength(r, words) {
  const rs = scNum(r.rs63Pctile);
  const rv = scNum(r.rvol20);
  if (words) {
    const rsTxt = rs === null ? "RS unknown" : `Top ${Math.max(1, Math.round(rs))}%`;
    const rvTxt = rv === null ? "volume unknown" : (rv >= 3 ? "high volume" : (rv >= 1 ? "normal volume" : "quiet volume"));
    return { txt: `${rsTxt} · ${rvTxt}`,
      title: `relative strength ${rs === null ? "not in this row" : `— the ${Math.max(1, Math.round(rs))}th percentile of 63-session returns`} · volume ${rv === null ? "not in this row" : `${rv.toFixed(1)}× its 20-day average (under 1× is quieter than usual)`}` };
  }
  const rsTxt = rs === null ? "RS —" : `RS ${Math.max(1, Math.round(rs))}`;
  const rvTxt = rv === null ? "RV —" : `RV ${rv.toFixed(1)}x`;
  return { txt: `${rsTxt} · ${rvTxt}`,
    title: `63-session return percentile ${rs === null ? "not in this row" : rs} · 20-day volume ratio ${rv === null ? "not in this row" : rv + "×"}` };
}
function crDistance(lv, words) {
  const d = (lv && lv.distPct !== null && lv.distPct !== undefined && isFinite(lv.distPct)) ? Number(lv.distPct) : null;
  if (d === null) return { txt: "— no trigger", cls: "", title: "distance to the trigger not computed — no plan trigger or no price in this row" };
  const above = d < 0;                                  // M5: distPct < 0 = price above the trigger
  const pct = Math.abs(d).toFixed(1);
  const adr = (lv.distAdr !== null && lv.distAdr !== undefined) ? Math.abs(lv.distAdr).toFixed(1) : null;
  const where = above ? `${pct}% above the trigger` : `${pct}% below the trigger`;
  const title = `${where}${adr ? ` · ${adr} ADR` : ""} — the arrow points where price sits against the trigger; below the trigger is the actionable side`;
  if (words) return { txt: above ? "just above" : `needs +${pct}%`, cls: above ? "cr-dist-above" : "cr-dist-below", title };
  return { txt: `${pct}% ${above ? "↑" : "↓"}`, cls: above ? "cr-dist-above" : "cr-dist-below", title };
}
function crAdr(r, words) {
  const a = (scNum(r.adr20) !== null) ? scNum(r.adr20) : scNum(r.atrp20);
  if (a === null) return { txt: "— no ADR", title: "20-day average daily range not computed — adr20/atrp20 are missing from this row" };
  return { txt: words ? `swings ${a.toFixed(1)}%/day` : `${a.toFixed(1)}%`,
    title: `20-day average daily range ${a}% of price — how much the stock typically moves in a day` };
}

// ── cols 7–8: the two 4-segment meters ──────────────────────────────────────
// Real <i> segments (6×10px, styled in ui/css/app.css) — never glyphs, never a
// digit in the Beginner label (P1-12).
function crSegHtml(ticks) {
  let out = "";
  for (let i = 0; i < CR_SEG_TOTAL; i++) out += `<i class="cr-seg${i < ticks ? " on" : ""}" aria-hidden="true"></i>`;
  return out;
}
function crCleanCell(r, words) {
  const chop = (r && (r.chopscore !== null && r.chopscore !== undefined ? r.chopscore
    : (r.chopScore !== null && r.chopScore !== undefined ? r.chopScore
    : (r.chop !== null && r.chop !== undefined ? r.chop : null)))) ?? null;
  if (chop === null || !isFinite(chop)) {
    // Fix 2026-09-26: chopscore is absent from every row in this build, so this
    // cell rendered "▯▯▯ — chop score not computed" on every card — permanent
    // dev-facing noise, not a fact. No segments, no dash, no words: the element
    // stays (the row is a fixed CSS grid; other tooling anchors columns on
    // .cr-clean) but carries no visible content, so the column reads empty.
    return { html: `<span class="cr-clean cr-tone-none" aria-hidden="true"></span>`, title: "" };
  }
  const word = chop < 50 ? "Clean" : (chop < 60 ? "Fair" : "Loose");
  const ticks = chop < 50 ? 4 : (chop < 60 ? 2 : 1);
  const tone = chop < 50 ? "ok" : (chop < 60 ? "warn" : "bad");
  return { html: `<span class="cr-clean cr-tone-${tone}"${scCopyAttr("cr-clean", `chopscore ${chop}`)}>${crSegHtml(ticks)} <span class="cr-word">${word}</span></span>`,
    title: `chopscore ${chop} — <50 clean · 50–60 fair · ≥60 loose (the word is the reading; the segments are the coarse bar)` };
}
function crRoomCell(lv, words) {
  const room = (lv && lv.stopRoomAdr !== null && lv.stopRoomAdr !== undefined && isFinite(lv.stopRoomAdr)) ? Number(lv.stopRoomAdr) : null;
  // D1 (addendum §3.1): stop room is a DISTANCE and can never be negative. A
  // negative reading means the price sits below the stop — a different state,
  // rendered as itself, never as a negative room.
  const belowStop = !!(lv && lv.entryPrice !== null && lv.entryPrice !== undefined && lv.stop !== null && lv.stop !== undefined
    && isFinite(lv.entryPrice) && isFinite(lv.stop) && lv.entryPrice <= lv.stop);
  if (belowStop) {
    return { html: `<span class="cr-room cr-tone-bad"${scCopyAttr("cr-room", "price below stop")}>${crSegHtml(0)} <span class="cr-word">price below stop — plan void</span></span>`,
      title: `price ₹${Number(lv.entryPrice).toFixed(2)} sits at or below the stop ₹${Number(lv.stop).toFixed(2)} — the plan is void, not a room reading` };
  }
  if (room === null) {
    return { html: `<span class="cr-room cr-tone-none"${scCopyAttr("cr-room")}>${crSegHtml(0)} <span class="cr-word">— <span class="cr-why">stop room not computed</span></span></span>`,
      title: "stop room not computed — the plan carries no ADR unit, so the distance cannot be stated in ADR" };
  }
  const word = room >= 1.5 ? "roomy" : (room >= 1.0 ? "OK" : (room >= 0.75 ? "tight" : "inside noise"));
  const ticks = room >= 1.5 ? 4 : (room >= 1.0 ? 3 : (room >= 0.75 ? 2 : 1));
  const tone = room >= 1.0 ? "ok" : (room >= 0.75 ? "warn" : "bad");
  return { html: `<span class="cr-room cr-tone-${tone}"${scCopyAttr("cr-room", words ? word : `${room.toFixed(1)} ADR`)}>${crSegHtml(ticks)} <span class="cr-word">${words ? word : `${room.toFixed(1)} ADR`}</span></span>`,
    title: `${room.toFixed(2)} ADR from the planned entry to the stop (stop room — whether the stop sits outside normal noise; the same number as the stop width) — ≥1.5 roomy · 1.0–1.5 OK · 0.75–1.0 tight · <0.75 inside noise` };
}

// ── col 9: the reward (M4's rr, in the row's own voice) ─────────────────────
function crRewardCell(lv, words) {
  if (!lv) return { html: `<span class="cr-rr cr-rr-none"${scCopyAttr("cr-rr")}>— <span class="cr-why">no plan</span></span>`, title: "no plan for this row — no reward to state" };
  // the passed-target rule (owner review 2026-09-23, P3-84): the target is at or
  // behind today's close — say so, never print a positive ratio
  const tState = (typeof window.planTargetState === "function") ? window.planTargetState(lv) : { state: "live", rr: lv.rr };
  if (tState.state === "passed") {
    const t = `target ₹${Number(lv.target).toFixed(2)} is at or behind tonight's close${tState.px ? ` ₹${Number(tState.px).toFixed(2)}` : ""} — target already passed; reward-to-risk unavailable`;
    return { html: `<span class="cr-rr cr-rr-bad" role="text" aria-label="target already passed; reward-to-risk unavailable" title="${scEsc(t)}"${scCopyAttr("cr-rr", "passed")}>${words ? "target already passed" : "passed"}</span>`, title: t };
  }
  const rr = (tState.state === "live" && tState.rr !== null && tState.rr !== undefined && isFinite(tState.rr)) ? Number(tState.rr) : null;
  if (rr === null) {
    // D4: the dash states its reason (a bare "—" read as a value)
    const why = (lv.targetFlag === "no-overhead") ? "no overhead level found" : "no target published";
    return { html: `<span class="cr-rr cr-rr-none"${scCopyAttr("cr-rr")}>— <span class="cr-why">${why}</span></span>`,
      title: (lv.targetFlag === "no-overhead")
        ? "no overhead level found — no candidate target sits above the entry in this payload; the R-ladder still shows the trade's own R multiples"
        : "this plan publishes no target — the reward-to-risk is withheld, never invented" };
  }
  const shortfall = lv.rrShortfall === true;
  const bad = rr < 1 || shortfall;
  const txt = shortfall
    ? (words ? `thin overhead — only ${rr.toFixed(1)}× risk` : `${rr.toFixed(1)}R thin`)
    : (words ? `reward ${rr.toFixed(1)}× risk` : `${rr.toFixed(1)}R${bad ? " !" : ""}`);
  const cls = bad ? "cr-rr cr-rr-bad" : "cr-rr";
  return { html: `<span class="${cls}"${scCopyAttr("cr-rr", shortfall ? `thin overhead ${rr.toFixed(1)}R` : (words ? `reward ${rr.toFixed(1)}× risk` : `${rr.toFixed(1)}R`))}>${txt}</span>`,
    title: shortfall ? `thin overhead: best target only ${rr.toFixed(1)}R — no candidate level above the entry clears the profile's minimum`
      : (bad ? "reward-to-risk below 1 — the target is closer than the stop" : "reward-to-risk: target distance divided by stop distance") };
}

// ── col 10: the quality score + its coverage ────────────────────────────────
function crQualityCell(r, words) {
  const q = scNum(r.qScore);
  const cov = scNum(r.qCoverage);
  if (q === null) {
    return { html: `<span class="cr-q cr-q-none"${scCopyAttr("cr-q")}>— <span class="cr-why">not in row</span></span>`, title: "qScore not computed — quality unknown, not 'good'" };
  }
  const pct = (cov !== null) ? `${Math.round((cov / 8) * 100)}%` : null;
  if (words) {
    const word = q >= 70 ? "strong" : (q >= 40 ? "fair" : "weak");
    return { html: `<span class="cr-q"${scCopyAttr("cr-q", word)}>${word}</span>`,
      title: `quality score ${Math.round(q)} of 100 · ${cov !== null ? cov : "—"} of 8 inputs available (strong ≥70 · fair 40–69 · weak <40)` };
  }
  return { html: `<span class="cr-q num"${scCopyAttr("cr-q", `Q ${Math.round(q)}${pct ? "@" + pct : ""}`)}>Q ${Math.round(q)}${pct ? `<span class="cr-cov">@${pct}</span>` : ""}</span>`,
    title: `quality score ${Math.round(q)} of 100 · ${cov !== null ? cov : "—"} of 8 quality inputs available${pct ? ` (${pct})` : ""}` };
}

// ── col 2: the identity block (4 lines, each one ellipsised) ────────────────
// Owner-gate defect 1a: the identity cell's own safety-net truncation. With
// the rank/grade order fixed above, the identity cell lands back in its own
// (160px numbers / 212px words) track and most NSE symbols + price fit
// whole; this is the belt-and-braces limit for the rare long symbol so it
// can never push the price (or the row) past the column — ellipsis only
// beyond ~14 chars, full name still in the line's title attribute.
function crSymTrunc(sym) {
  const s = String(sym || "");
  return s.length > 14 ? s.slice(0, 13) + "…" : s;
}
function crIdentityHtml(r, lv, words) {
  const w = words === true;
  const pxTxt = (r.px !== null && r.px !== undefined && isFinite(r.px))
    ? `₹${Number(r.px).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "₹—";
  // A5: `d4` is jargon — plain copy says "on the list 4 days".
  const fresh = r.isNew ? (w ? "new tonight" : "d1") : (r.setupAge ? (w ? `on the list ${r.setupAge} days` : `d${r.setupAge}`) : "");
  const ind = r.sub || r.ind || "industry not in this row";
  let themeHtml = `<span class="cr-theme cr-theme-none">theme —</span>`;
  let t = null;
  try { if (typeof getThemeContext === "function") t = getThemeContext(r); } catch (_) { t = null; }
  if (t) {
    const delta = t.rankDelta5d;
    const up = (delta > 0 || t.stateToken === "ACCEL");
    const down = (delta < 0 || t.stateToken === "FADE" || t.stateToken === "DETER");
    const trail = up ? "trail rising" : (down ? "trail falling" : "trail flat");
    const token = t.stateToken && t.stateToken !== "—" ? t.stateToken : "theme";
    const cls = up ? "up" : (down ? "down" : "flat");
    const rank = (t.rankRs63 !== null && t.rankRs63 !== undefined && isFinite(t.rankRs63)) ? Math.round(t.rankRs63) : null;
    // A5: `theme #40 ACCEL` → "industry ranked #40, improving" (the token itself
    // is jargon and never reaches the word column).
    themeHtml = w
      ? `<span class="cr-theme ${cls}"${scCopyMark("cr-theme")}>industry ranked ${rank === null ? "—" : "#" + rank}, ${up ? "improving" : (down ? "fading" : "flat")}</span>`
      : `<span class="cr-theme ${cls}"${scCopyMark("cr-theme")}>${scEsc(token)} · ${trail}</span>`;
  }
  const patternRaw = (lv && lv.pattern) ? lv.pattern : (r.patternName || (r.planFamily ? r.planFamily : "pattern not in this row"));
  // A5: a family name is jargon too — plain copy prints the A6 tag's own
  // sentence (the same explainer the tag's hover carries), never the code.
  let pattern = patternRaw;
  if (w) {
    const fam = (lv && lv.family) ? lv.family : r.planFamily;
    const tag = (typeof paTagFor === "function") ? paTagFor(fam) : null;
    pattern = tag ? `${tag.label} — ${tag.why}` : "setup type not in the word list yet";
  }
  const freshTitle = fresh
    ? (r.isNew ? "new setup tonight — first session on the shortlist" : `carried-over setup — day ${r.setupAge} on the shortlist`) : "";
  return `<div class="cr-id"${scCopyAttr("cr-id")}>` +
    // STEP 5 (2026-09-26): the industry and pattern are folded into line 1's
    // tooltip, because on a COLLAPSED row lines 2 and 4 are hidden to keep the row
    // at its 76px one-line height. Hiding a line without moving its text would have
    // DELETED a fact, which the spec forbids; the tooltip is where the full string
    // already lived, so nothing is lost and the expanded card still shows it in full.
    `<div class="cr-line1" title="${scEsc(`last close ${pxTxt} · ${ind} · ${patternRaw}`)}">` +
      (typeof scFamilyGlyphHtml === "function" ? scFamilyGlyphHtml(r) : "") +
      `<b class="cr-sym">${scEsc(crSymTrunc(r.s))}</b> <span class="cr-px num">${pxTxt}</span>` +
      (fresh ? `<span class="cr-d1" title="${scEsc(freshTitle)}">${scEsc(fresh)}</span>` : "") + `</div>` +
    `<div class="cr-line2" title="${scEsc(ind)}">${scEsc(ind)}</div>` +
    `<div class="cr-line3" title="${scEsc(t ? `theme rank ${t.rankRs63 || "—"} by 63-session RS, ${t.stateToken || "—"}${t.rankDelta5d !== null && t.rankDelta5d !== undefined ? `, moved ${t.rankDelta5d} places in 5 sessions` : ""}` : "no theme context for this row")}">${themeHtml}</div>` +
    `<div class="cr-line4" title="${scEsc(patternRaw)}">${scEsc(pattern)}</div>` +
  `</div>`;
}

// ── col 3: the sparkline (canvas markup + the one paint pass) ───────────────
// Y-RANGE FROM THE CANDLES ONLY (addendum §3.1 col 3 / C6): pivot and stop are
// NOT folded into the window, so a far stop can never squash the candles flat
// (BLUESTONE, FEDDERSHOL). A stop outside the window becomes a 4px edge arrow
// labelled `stop ↓` (or `stop ↑` when it sits above the window).
function crSparkBars(r) { return miniBars(r).slice(-CR_SPARK_MAX); }
function crSparkGeom(bars, cssW, cssH) {
  let lo = Infinity, hi = -Infinity;
  for (const b of bars) { if (b.l < lo) lo = b.l; if (b.h > hi) hi = b.h; }
  if (!isFinite(lo) || !isFinite(hi) || !(hi > lo)) { const mid = ((lo + hi) / 2) || 0; lo = mid - 0.5; hi = mid + 0.5; }
  const pad = 3;
  const plot = Math.max(1, cssH - pad * 2);
  const n = Math.max(1, bars.length);
  const slot = cssW / n;
  return { lo, hi, pad, plot, n, slot,
    yOf: (p) => pad + plot * (1 - (p - lo) / (hi - lo)),
    xOf: (i) => slot * (i + 0.5) };
}
function crSparkCanvasHtml(r) {
  const bars = crSparkBars(r);
  if (!bars.length) return "";
  const plan = g1PlanFor(r);
  const pivot = (plan.ok && plan.pivot !== null && plan.pivot !== undefined) ? Number(plan.pivot) : null;
  const stop = (plan.ok && plan.stop !== null && plan.stop !== undefined) ? Number(plan.stop) : null;
  const g = crSparkGeom(bars, CR_SPARK_W, CR_SPARK_H);
  const stopOut = (stop !== null && (stop < g.lo || stop > g.hi));
  const title = `last ${bars.length} sessions, real candles` +
    (pivot !== null ? ` · trigger ₹${mcPrice(pivot)} band` : "") +
    (stop !== null ? (stopOut ? ` · stop ₹${mcPrice(stop)} sits outside this window — the edge arrow points at it` : ` · stop ₹${mcPrice(stop)} band`) : "");
  return `<canvas class="cr-spark" width="${CR_SPARK_W * 2}" height="${CR_SPARK_H * 2}" style="width:${CR_SPARK_W}px;height:${CR_SPARK_H}px" role="img" aria-label="${scEsc(title)}"${scCopyAttr("cr-spark")}></canvas>`;
}
function crSparkPlaceholder(r) {
  const why = miniBars(r).length ? "the chart is omitted" : "no candle history for this symbol in this session's store";
  return `<span class="cr-spark-none" title="${scEsc(why)}"${scCopyAttr("cr-spark")}>—</span>`;
}
// The one paint pass: DPR-scaled, candles + the dashed trigger, the edge arrow
// for an off-range stop. Every failure is silent (a row must never break).
function paintCandSpark(el, r, opts) {
  try {
    if (!el || typeof el.querySelector !== "function") return false;
    const cv = el.querySelector("canvas.cr-spark");
    if (!cv || typeof cv.getContext !== "function") return false;
    const bars = crSparkBars(r);
    if (!bars.length) return false;
    const plan = g1PlanFor(r);
    const pivot = (plan.ok && plan.pivot !== null && plan.pivot !== undefined) ? Number(plan.pivot) : null;
    const stop = (plan.ok && plan.stop !== null && plan.stop !== undefined) ? Number(plan.stop) : null;
    const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
    const o = opts || {};
    const cssW = Math.max(CR_SPARK_W, Number(o.width) || CR_SPARK_W);
    const cssH = Math.max(CR_SPARK_H, Number(o.height) || CR_SPARK_H);
    try { cv.style.width = cssW + "px"; cv.style.height = cssH + "px"; } catch (_) {}
    cv.width = Math.round(cssW * dpr);
    cv.height = Math.round(cssH * dpr);
    const ctx = cv.getContext("2d");
    if (!ctx) return false;
    if (typeof ctx.setTransform === "function") ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (ctx.clearRect) ctx.clearRect(0, 0, cssW, cssH);
    const g = crSparkGeom(bars, cssW, cssH);
    const bw = Math.max(1, Math.min(g.slot * 0.62, 4));
    for (let i = 0; i < bars.length; i++) {
      const b = bars[i];
      const ink = (b.c >= b.o) ? MINI_UP_INK : MINI_DOWN_INK;
      const x = g.xOf(i);
      ctx.strokeStyle = ink;
      ctx.fillStyle = ink;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(x, g.yOf(b.h));
      ctx.lineTo(x, g.yOf(b.l));
      ctx.stroke();
      const yTop = g.yOf(Math.max(b.o, b.c));
      const yBot = g.yOf(Math.min(b.o, b.c));
      ctx.fillRect(x - bw / 2, yTop, bw, Math.max(1, yBot - yTop));
    }
    // §6.2: trigger/stop as shaded horizontal bands (blue 12% / red 12%) with a
    // 2px solid edge — never thin dashed lines in this mini context. Off-range
    // stop keeps the edge arrow so a far stop is still readable.
    if (pivot !== null) {
      const y = Math.max(g.pad, Math.min(g.pad + g.plot, g.yOf(pivot)));
      ctx.fillStyle = "rgba(31,59,255,0.12)";
      ctx.fillRect(0, y - 2, cssW, 4);
      ctx.strokeStyle = MINI_PIVOT_INK;
      ctx.lineWidth = 2;
      if (ctx.setLineDash) ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(cssW, y);
      ctx.stroke();
    }
    if (stop !== null && stop >= g.lo && stop <= g.hi) {
      const y = Math.max(g.pad, Math.min(g.pad + g.plot, g.yOf(stop)));
      ctx.fillStyle = "rgba(200,16,46,0.12)";
      ctx.fillRect(0, y - 2, cssW, 4);
      ctx.strokeStyle = MINI_STOP_INK;
      ctx.lineWidth = 2;
      if (ctx.setLineDash) ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(cssW, y);
      ctx.stroke();
    } else if (stop !== null && (stop < g.lo || stop > g.hi)) {
      const atBottom = stop < g.lo;
      const y = atBottom ? cssH - 1 : 1;
      const dir = atBottom ? 1 : -1;
      ctx.fillStyle = MINI_STOP_INK;
      ctx.beginPath();
      ctx.moveTo(cssW - 3, y);
      ctx.lineTo(cssW - 11, y);
      ctx.lineTo(cssW - 7, y + dir * 4);
      ctx.closePath();
      ctx.fill();
      ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const lab = atBottom ? "stop ↓" : "stop ↑";
      const tw = mcTextW(ctx, lab) + 6;
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(0, y - (atBottom ? 12 : -12), tw, 12);
      ctx.fillStyle = MINI_STOP_INK;
      if (ctx.fillText) ctx.fillText(lab, 3, y - (atBottom ? 6 : -6));
    }
    return true;
  } catch (_) { return false; }
}
// Insert-or-paint, the same shape as mountMiniCandles: a row built before the
// gzip CANDLE_STORE decoded carries the `—` placeholder; when the store lands
// the canvas is mounted in its grid slot and drawn.
function mountCandSpark(el, r) {
  if (!el || typeof el.querySelector !== "function") return false;
  let cv = null;
  try { cv = el.querySelector("canvas.cr-spark"); } catch (_) { cv = null; }
  if (!cv) {
    const html = crSparkCanvasHtml(r);
    if (!html) return false;
    try {
      const note = el.querySelector(".cr-spark-none");
      if (note && note.parentNode) { note.insertAdjacentHTML("beforebegin", html); note.parentNode.removeChild(note); }
      else {
        const id = el.querySelector(".cr-id");
        if (!id) return false;
        id.insertAdjacentHTML("afterend", html);
      }
    } catch (_) { return false; }
    try { cv = el.querySelector("canvas.cr-spark"); } catch (_) { cv = null; }
    if (!cv) return false;
  }
  return paintCandSpark(el, r);
}
// The store-ready pass (initCandleStore) fills the rows that were built before
// the store decoded, and the expanded cards' own mini charts. ONE guarded pass.
function fillVisibleRowSparks() {
  if (typeof document === "undefined" || !document.querySelectorAll) return 0;
  let rows = [];
  try { rows = allActiveRows(); } catch (_) { rows = []; }
  const byS = new Map(rows.map((x) => [x.s, x]));
  let n = 0;
  document.querySelectorAll("#radar-sections .cand-row[data-sym]").forEach((el) => {
    if (el.classList && el.classList.contains("cr-hidden")) return;
    const r = byS.get(el.getAttribute("data-sym"));
    if (r && mountCandSpark(el, r)) n += 1;
  });
  document.querySelectorAll("#radar-sections .sc-expanded").forEach((el) => {
    const r = byS.get(el.getAttribute("data-sym"));
    if (r && mountMiniCandles(el, r)) n += 1;
  });
  return n;
}

// ── the row's HTML (all 11 columns, in grid order) ──────────────────────────
function candRowHtml(row, opts) {
  const o = opts || {};
  const r = row || {};
  const mode = scMode(o);
  const words = SC_IS_BEGINNER(mode);
  const lv = scLevels(r);
  const grade = crGrade(r);
  const rankTxt = scRankText(o.rank);
  const clean = crCleanCell(r, words);
  const room = crRoomCell(lv, words);
  const dist = crDistance(lv, words);
  const adr = crAdr(r, words);
  const strength = crStrength(r, words);
  const reward = crRewardCell(lv, words);
  const q = crQualityCell(r, words);
  const st = crStatus(r, lv);
  const spark = miniBars(r).length ? crSparkCanvasHtml(r) : crSparkPlaceholder(r);
  // PART A (P3-10/P3-12): the row carries its family TAGS (A6, each with its own
  // edge chip) and its ONE plain sentence (A4) — the sentence for the bucket the
  // row is in. Both are part of the row, so a probe reads them off the same
  // element the owner clicks.
  const paLine = (function () {
    const tags = (typeof paTagsHtml === "function") ? paTagsHtml(r) : "";
    let sent = null;
    if (o.bucket && typeof paSentence === "function") sent = paSentence(r, lv, o.bucket, words);
    const sTxt = (sent && sent.text) ? sent.text : "";
    if (!tags && !sTxt) return "";
    const kind = (sent && sent.kind) ? sent.kind : "none";
    return `<span class="cr-pa" data-pa-kind="${scEsc(kind)}">` +
      (sTxt ? `<span class="cr-sentence"${scCopyAttr("pa-sentence")}>${scEsc(sTxt)}</span>` : "") +
      (tags ? `<span class="pa-tags">${tags}</span>` : "") +
    `</span>`;
  })();
  // Fix 2026-09-27 (owner-gate defect 1a/1b): the CSS grid templates
  // (app.css .cand-row / .has-grade / .beg) all put RANK first, then the
  // 34px GRADE track, then identity (".cand-row.has-grade hook: a graded row
  // gains a 34px track between the rank and the identity" — app.css:2471-2474).
  // This function emitted grade BEFORE rank, one DOM item ahead of every
  // track the CSS defines — so every cell from identity onward landed one
  // column short of its own track (identity got the sparkline's 104px track,
  // strength got distance's, and so on), which is the actual cause of the
  // name/price truncation ("RAMKY ₹312…") and the right-edge overflow
  // ("reward 7.8× ris…"). Swapped to match the CSS order; no app.css edit
  // needed or made (out of scope for this pass).
  const html = (rankTxt ? `<span class="cr-rank num" title="rank ${Number(o.rank)} in this list (not a universe rank)"${scCopyMark("cr-rank")}>${rankTxt}</span>` : `<span class="cr-rank"></span>`) +
    (grade ? grade : `<span class="cr-grade cr-grade-none" aria-hidden="true"></span>`) +
    crIdentityHtml(r, lv, words) +
    spark +
    `<span class="cr-strength num" title="${scEsc(strength.title)}"${scCopyAttr("cr-strength")}>${scEsc(strength.txt)}</span>` +
    `<span class="cr-dist num ${dist.cls}" title="${scEsc(dist.title)}"${scCopyAttr("cr-dist")}>${scEsc(dist.txt)}</span>` +
    `<span class="cr-adr num" title="${scEsc(adr.title)}"${scCopyAttr("cr-adr")}>${scEsc(adr.txt)}</span>` +
    clean.html +
    // Owner-gate defect 1b (Desk V2 §6/§7): the stop-room meter and the
    // reward/R:R cell are REMOVED from the row — one plan sentence per row,
    // details in the drawer (the expanded card already shows both: the
    // meters row via makeWordMeters/scMetersRow and the reward line via
    // scRewardHtml/scPlanBlock, neither of which this change touches).
    // room/reward are still computed above (`room`, `reward`) only so
    // nothing else that reads them breaks; they are simply not emitted, and
    // (see makeCandRow) the row's OWN inline grid-template-columns is sized
    // for exactly the cells this function actually emits — no reserved
    // placeholder track needed for a cell that no longer exists.
    // K4 (Desk V2 handoff 2026-09-26, Step 1): the `Q nn@n/8` quality chip is
    // REMOVED from radar rows. crQualityCell is kept - the Q score is not lost, it
    // moves to the drawer's Details block in Step 4, where there is room for it.
    // `q` is still computed above so that call stays; it is simply not emitted.
    `<span class="cr-status ${st.cls}" title="${scEsc(st.text + " — " + st.why)}"${scCopyAttr("cr-status", st.text)}>${st.text}</span>` +
    paLine;
  void q; void room; void reward;   // K4-style: computed for callers/consumers, not rendered on the row.
  return words ? scWordsScrubHtml(html) : html;
}

// ── the element + the expansion (P1-10) ─────────────────────────────────────
// `.sc-expanded` is the ONE expanded body (the full card, full width, directly
// below its row). The row's own state is `aria-expanded` — deliberately NOT a
// second `.open` class, so `.cand-row.open, .sc-expanded` matches exactly one
// element while a row is open (plan 2 P1-10's probe).
function crExpandedEl(row, opts) {
  if (typeof makeStockCardEl !== "function") return null;
  const o = opts || {};
  const el = makeStockCardEl(row, { mode: scMode(o), density: "expanded" });
  if (!el) return null;
  el.classList.add("sc-expanded");
  // The management line (levels.js §2.3) — the expanded card is its ONLY home
  // in the list (the row never carries it, P1-10).
  try {
    const lv = scLevels(row);
    if (lv && typeof window.planManagementLine === "function") {
      const line = window.planManagementLine(lv);
      const anchor = el.querySelector(".sc-plan") || el.querySelector(".sc-body");
      if (anchor && line && typeof anchor.insertAdjacentHTML === "function") {
        anchor.insertAdjacentHTML("beforeend", `<div class="sc-management" title="what to do after the entry fills — breakeven at +1R, then the trail">${scEsc(line)}</div>`);
      }
    }
  } catch (_) { /* the management line is never fatal */ }
  return el;
}
function candRowOpen(el, row, opts) {
  if (!el || !el.parentNode) return null;
  const nxt = el.nextElementSibling;
  if (nxt && nxt.classList && nxt.classList.contains("sc-expanded")) return nxt;
  const body = crExpandedEl(row, opts);
  if (!body) return null;
  try { el.insertAdjacentElement("afterend", body); } catch (_) { return null; }
  el.setAttribute("aria-expanded", "true");
  try { mountMiniCandles(body, row); } catch (_) {}
  try { if (typeof applyExplain === "function") applyExplain(body); } catch (_) {}
  return body;
}
function candRowClose(el) {
  if (!el) return false;
  el.setAttribute("aria-expanded", "false");
  const nxt = el.nextElementSibling;
  if (nxt && nxt.classList && nxt.classList.contains("sc-expanded") && nxt.parentNode) {
    nxt.parentNode.removeChild(nxt);
    return true;
  }
  return false;
}
function candRowToggle(el, row, opts) {
  const open = el && el.getAttribute && el.getAttribute("aria-expanded") === "true";
  if (open) return candRowClose(el) ? null : null;
  // one expanded row at a time (a click-driven open closes the others)
  try {
    if (typeof document !== "undefined" && document.querySelectorAll) {
      document.querySelectorAll(".cand-row[aria-expanded=\"true\"]").forEach((x) => { if (x !== el) candRowClose(x); });
    }
  } catch (_) { /* never fatal */ }
  return candRowOpen(el, row, opts);
}
// The documented expanded hook (P3-03 (b)): rows render collapsed by default
// (app.js no longer auto-expands READY); this setter is for the row's own
// click/Enter toggle. Call it after the row is in the document
// (insertAdjacentElement needs a parent).
function candRowSetExpanded(el, row, on, opts) {
  if (!el) return null;
  if (on === false) { candRowClose(el); return null; }
  return candRowOpen(el, row, opts);
}
// makeCandRow(row, {mode, rank, paint, expanded}) -> the `.cand-row` element.
// `paint:false` skips the sparkline pass (a row rendered hidden by `show more`
// is painted when it is revealed, so the page never pays for 300 canvases).

// §6.2 Setups row hover expands the mini-candle spark (re-paint; reduced-motion snaps).
const CR_SPARK_EXPAND_H = 72;
const CR_SPARK_EXPAND_W = 160;
function scWireCandSparkExpand(el, r) {
  if (!el || !r) return;
  if (!el.querySelector("canvas.cr-spark")) return;
  if (el.dataset.sparkExpandWired === "1") return;
  el.dataset.sparkExpandWired = "1";
  const paint = (h, w) => { try { paintCandSpark(el, r, { height: h, width: w }); } catch (_) {} };
  el.addEventListener("mouseenter", () => {
    el.classList.add("cr-spark-exp");
    paint(CR_SPARK_EXPAND_H, CR_SPARK_EXPAND_W);
  });
  el.addEventListener("mouseleave", () => {
    el.classList.remove("cr-spark-exp");
    paint(CR_SPARK_H, CR_SPARK_W);
  });
}

function makeCandRow(row, opts) {
  if (typeof document === "undefined" || !document.createElement) return null;
  const o = opts || {};
  const r = row || {};
  const mode = scMode(o);
  const el = document.createElement("div");
  el.className = "cand-row" + (SC_IS_BEGINNER(mode) ? " beg" : "");
  // Owner-gate defect 1a/1b (2026-09-27): app.css defines THREE different
  // grid-template-columns for `.cand-row` / `.has-grade` / `.beg`, each
  // written for a specific count and order of cells — and `.beg` (the words
  // template actually in force on every screenshot in the audit) has NO
  // track for the grade chip at all, while candRowHtml always emits one
  // (real chip or empty placeholder). Any mismatch between what this
  // function emits and what app.css assumes silently shifts every cell one
  // column over (the root cause of "RAMKY ₹312…" and "reward 7.8× ris…").
  // Rather than keep three CSS templates in lockstep with candRowHtml by
  // hand (fragile — app.css is edited by a different pass than this file),
  // the row now carries its OWN inline template, sized for exactly the 9
  // cells candRowHtml emits (rank, grade, identity, spark, strength, dist,
  // adr, clean, status — room/reward removed per 1b) — inline style
  // out-specifies any app.css rule, so this is correct regardless of what
  // app.css's own templates say. Identity is widened to fit "SYMBOL ₹price"
  // (1a); the status column is `1fr` so it stays flush right via the
  // existing `.cr-status{justify-self:end}` rule, unchanged.
  el.style.gridTemplateColumns = SC_IS_BEGINNER(mode)
    ? "28px 34px 220px 104px 170px 90px 90px 116px 1fr"
    : "28px 34px 200px 104px 128px 64px 56px 92px 1fr";
  el.setAttribute("data-sym", r.s || "");
  el.setAttribute("role", "button");
  el.setAttribute("tabindex", "0");
  el.setAttribute("aria-expanded", "false");
  el.title = `${r.s || "row"} — click to expand the full card (plan, chart, actions)`;
  el.innerHTML = candRowHtml(r, o);
  // PART A: a row that carries the A4 sentence / family tags needs the height to
  // hold them (the Unidesk row's own 76px template is for the one-line variant).
  const hasPa = (function () { try { return !!el.querySelector(".cr-pa"); } catch (_) { return false; } })();
  if (hasPa) el.classList.add("cr-has-pa");
  else el.style.height = CR_ROW_H + "px";
  try {
    el.addEventListener("click", (ev) => {
      if (ev && ev.stopPropagation) ev.stopPropagation();
      candRowToggle(el, r, o);
    });
    el.addEventListener("keydown", (ev) => {
      if (ev && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); candRowToggle(el, r, o); }
    });
  } catch (_) { /* no listener support (harness stub) */ }
  if (o.paint !== false) { try { mountCandSpark(el, r); } catch (_) {} }
  try { scWireCandSparkExpand(el, r); } catch (_) {}
  return el;
}

// ============================================================================
// PART K — THE FOCUS ZONE (design/DESIGN_UPLIFT_V1_2026-09-23.md Part K; plan 3
// tasks P3-04 (K1 cohorts, K1.1 earnings-feed join, K1.2 IPO base types),
// P3-05 (K2 status ladder, K3 Focus card, K4 ranking/cap, K5 strip) and
// P3-06 (K6 zone scoreboard)).
//
// Everything below is a PURE FUNCTION of (row, candles, regime, feed values the
// builder published) — no DOM reads, no STATE, no DATA. That is deliberate:
// tools/fz_probe.cjs loads THIS file in Node, replays the payload and re-verifies
// every cohort, status, pivot, entry, stop and size the builder published, so a
// rule can only be in one place in the UI and one place in the builder, and the
// probe is what keeps the two honest.
//
// The K1.2 rules constants live in ONE block (FZ_RULES) and nowhere else.
// ============================================================================

// ---------------------------------------------------------------- K constants
// The numeric thresholds of Part K, in one block, each with the source of the
// number. `Assumption:` where the source document states the rule in prose and
// the number that turns it into code is Claude's translation (uplift Part K,
// closing note — the owner confirms them before the gate).
const FZ_RULES = {
  // K1 · the three cohorts
  rsPctileMin: 90,              // doc: rs63Pctile >= 90
  leaderFamilies: ["FLAT_BASE_CHEAT", "BASE_ON_BASE", "HVC_RECLAIM", "SQUEEZE", "AVWAP_PP"],
  barredInWeakTape: ["MA_PULLBACK", "MA_RECLAIM"],   // doc: barred in CHOP and BEAR (2026-09-23 study)
  ipoBaseStartSessions: 25,     // Assumption: "base started within 25 sessions (≈ 5 weeks) of listing"
  ipoMaxListedSessions: 190,    // doc: listedSessions <= 190
  ipoMaxDepthPct: 35,           // doc: depth > 35% = bottom carving, not an IPO base
  ipoDayRetraceMaxPct: 50,      // doc (Stocksgeeks): the IPO-day range not retraced > 50%
  ipoMaxPivotAdr: 1,            // doc: price not more than 1 ADR above the pivot
  epMinSessions: 3,             // doc: a filing 3–60 sessions ago (widened from 2–15)
  epMaxSessions: 60,
  epEpsYoyMin: 25,              // doc: EPS YoY >= 25% ...
  epRevYoyMin: 15,              // ... with revenue YoY >= 15%
  epGapMinPct: 3,               // doc: a real reaction = gap >= 3% or first day >= +5%
  epFirstDayMinPct: 5,
  epQualityVerified: ["Good", "Great", "Excellent"],       // doc: filing + Good-or-better
  epVerdictVerified: ["BEAT", "STRONG_BEAT"],
  // common gates (all three cohorts)
  minAdtvCr: 5,                 // doc: adtvCr >= 5
  cap: { BULL: 8, CHOP: 5, BEAR: 3 },   // doc: regime cap BULL 8 / CHOP 5 / BEAR 3
  // K1.2 · Kedia base types (prose→rules translation, digest IPO_BASES_KEDIA_DIGEST.md)
  ipo: {
    jCurveListedMax: 7,         // doc: listedSessions <= 7
    jCurveContractBars: 3,      // doc: each of the last 3 ranges < the one before
    flagUpDays: 3,              // doc: 3+ up-days within the first 7 sessions
    flagWindowSessions: 7,
    flagBarsMin: 5,             // doc: then a 5–7 bar flag ...
    flagBarsMax: 7,
    flagHoldPct: 50,            // ... holding >= 50% of the up-move
    shallowDepthLo: 10,         // doc: depth 10–20%
    shallowDepthHi: 20,
    shallowNarrowDurationMax: 15,   // doc: duration <= 15 sessions
    shallowWideDurationMin: 15,     // doc: duration 15–130 sessions, VCP true
    shallowWideDurationMax: 130,
    deepDepthLo: 20,            // doc: depth 20–35%
    deepDepthHi: 35,
    deepNarrowDurationMin: 10,  // doc: duration 10–25 sessions
    deepNarrowDurationMax: 25,
    deepWideDurationMin: 25,    // doc: duration > 25 sessions, VCP true
    vRecoveryDepthMin: 25,      // doc: depth >= 25% ...
    vRecoverySessionsMax: 5,    // ... rose from the base low to within 3% of the left high in <= 5 sessions
    vRecoveryWithinPct: 3,
    tightAreaBars: 3,           // doc: >= 3 consecutive bars with rmvR <= 15, or an inside bar
    tightAreaRmvMax: 15,
    stopActMaxPct: 5,           // doc: stop <= 5% → ACT; > 5% → WATCH
    sellIntoStrengthPct: 20,    // doc (Kedia p.12): half on the first close >= +20% ...
    sellIntoStrengthUpDays: 3,  // ... or on the 3rd straight up-day, whichever comes first
    baseFirstTargetLo: 15,      // doc (Stocksgeeks): half at +15–20%
    baseFirstTargetHi: 20,
  },
  // K2 · the status ladder
  triggerTomorrowAdr: [-0.5, 0],   // doc: pastAdr between −0.5 and 0
  vcpWindows: 3,                   // doc: three 10-bar windows
  vcpWindowBars: 10,
  vcpR3MaxAdr: 3,                  // doc: r3 <= 3 × adr20
  tightenRmvMax: 15,               // doc: rmvR today <= 15 ...
  tightenFallSessions: 3,          // ... and the 5-bar average RMV has fallen for >= 3 sessions
  epNearPct: [-8, 2],              // doc: within −8% … +2% of max(edHigh, post-EP base high)
  ipoNearAdr: 1,                   // doc: price within 1 ADR below the pivot
  pullbackDownCloses: 3,           // doc: 3+ down closes with rmvR <= 40 on each
  pullbackRmvMax: 40,
  // K3 · the card
  gapSkipAdr: 0.5,                 // doc: skip if it opens above the trigger + 0.5 ADR (§4.2)
  // K6 · the scoreboard
  minForJudge: 30,                 // doc: n < 30 → too early to judge (n=N)
  dropSessions: 10,                // doc: DROP IF 10 sessions in the zone without triggering
  dropExtendedSessions: 3,         // doc: or status becomes Extended — wait for 3 sessions
  costRoundTrip: 0.0035,           // the plan engine's own cost model (levels.js COST_ROUND_TRIP)
};
function fzRules() { return FZ_RULES; }

// ---------------------------------------------------------------- small reads
function fzNum(v) { return (typeof v === "number" && isFinite(v)) ? v : null; }
function fzRound(v, d) {
  const n = fzNum(v);
  if (n === null) return null;
  const p = Math.pow(10, d === undefined ? 2 : d);
  return Math.round(n * p) / p;
}
// The candle window the card already draws (app.js getStockCandles -> the gzip
// store, or the row's own `candles` column). Bars are [o,h,l,c,v,date].
function fzBars(row) {
  if (!row) return [];
  try {
    if (typeof getStockCandles === "function") {
      const c = getStockCandles(row);
      if (c && c.length) return c;
    }
  } catch (_) { /* harness stub */ }
  if (Array.isArray(row.candles) && row.candles.length) return row.candles;
  return [];
}
function fzBarAt(bars, i) {
  const b = bars[i];
  if (!b) return null;
  if (Array.isArray(b)) return { o: fzNum(b[0]), h: fzNum(b[1]), l: fzNum(b[2]), c: fzNum(b[3]), v: fzNum(b[4]), d: b[5] };
  return { o: fzNum(b.o), h: fzNum(b.h), l: fzNum(b.l), c: fzNum(b.c), v: fzNum(b.v), d: b.d };
}
// Standard EMA, alpha = 2/(n+1), seeded with the first close (the builder's own
// ema convention, G63). Returns the LAST value, or null.
function fzEmaLast(values, n) {
  if (!Array.isArray(values) || values.length < n) return null;
  const k = 2 / (n + 1);
  let e = values[0];
  for (let i = 1; i < values.length; i++) e = values[i] * k + e * (1 - k);
  return e;
}
// The §2.5 "past the pivot" reading, in ADR units — the SAME formula levels.js
// computes as its entry-state input (pastAdr): ((px − pivot)/pivot × 100)/adr20.
// levels.js does not return it, so the K2 ladder re-derives it here, once.
function fzPastAdr(px, pivot, adr20) {
  const p = fzNum(px), pv = fzNum(pivot), a = fzNum(adr20);
  if (p === null || pv === null || a === null || pv <= 0 || a <= 0) return null;
  return ((p - pv) / pv * 100) / a;
}
function fzRegime(explicit) {
  if (explicit) return explicit;
  try {
    if (typeof DATA !== "undefined" && DATA && DATA.regime && DATA.regime.regime) return DATA.regime.regime;
  } catch (_) { /* TDZ / harness */ }
  const s = scState();
  return (s && s.regime) || null;
}
function fzPctWord(v, d) { return (v === null || v === undefined || !isFinite(v)) ? "—" : (v > 0 ? "+" : "") + Number(v).toFixed(d === undefined ? 1 : d) + "%"; }
function fzRs(v, d) { return (v === null || v === undefined || !isFinite(v)) ? "—" : Number(v).toFixed(d === undefined ? 2 : d); }

// ============================================================================
// K1 — THE THREE COHORTS. One function per cohort; nothing else enters the zone.
// ============================================================================

// The Leaders tag (uplift §7 rule; the tag's own UI lands later): above the
// 50DMA · the 50>150>200 alignment · within 5% of the 52-week high · at least
// 70% above the 52-week low · ADTV >= ₹5Cr. A null in ANY input is false — an
// absent reading is never a pass — and `leaderTagReason` names which input was
// missing, for the hover line the tag will carry.
function leaderTagCheck(row) {
  const r = row || {};
  const n = (k) => fzNum(r[k]);
  if (r.above50 !== true && r.above50 !== false) return { ok: false, reason: "Leaders tag: unknown — no 50DMA reading in this row" };
  if (n("adtvCr") === null) return { ok: false, reason: "Leaders tag: unknown — no 20-day ADTV in this row" };
  if (n("dist52Lo") === null || n("dist52Hi") === null) return { ok: false, reason: "Leaders tag: unknown — no 52-week high/low distance in this row" };
  if (typeof r.maAlign !== "string" || !r.maAlign) return { ok: false, reason: "Leaders tag: unknown — no MA alignment reading in this row" };
  if (r.above50 !== true) return { ok: false, reason: "Leaders tag: no — below the 50DMA" };
  if (r.maAlign !== "50>150>200") return { ok: false, reason: `Leaders tag: no — MA alignment is ${r.maAlign}` };
  if (n("dist52Hi") < -5) return { ok: false, reason: `Leaders tag: no — ${Math.abs(n("dist52Hi")).toFixed(1)}% below the 52-week high (needs within 5%)` };
  if (n("dist52Lo") < 70) return { ok: false, reason: `Leaders tag: no — only ${n("dist52Lo").toFixed(1)}% above the 52-week low (needs 70%)` };
  if (n("adtvCr") < FZ_RULES.minAdtvCr) return { ok: false, reason: `Leaders tag: no — ADTV ${scAdtv(n("adtvCr"))} below the ₹${FZ_RULES.minAdtvCr}Cr floor` };
  return { ok: true, reason: `Leaders tag: yes — above the 50DMA, 50>150>200, ${n("dist52Hi") >= 0 ? "at" : Math.abs(n("dist52Hi")).toFixed(1) + "% below"} the 52-week high, ${n("dist52Lo").toFixed(0)}% above the 52-week low, ADTV ${scAdtv(n("adtvCr"))}` };
}
function isLeader(row) { return leaderTagCheck(row).ok; }
function leaderTagReason(row) { return leaderTagCheck(row).reason; }

// The IPO carve-out the uplift names (§K1): below 200 sessions there is no
// 200-day average, so the tag reads c > ema10 > ema20 AND c > AVWAP from the
// listing day instead of the alignment. AVWAP needs the listing bar, which the
// builder publishes in `row.ipoBase.listedAvwap` when it can measure it.
function leaderTagCheckIpo(row) {
  const r = row || {};
  const closes = fzBars(r).map((b) => (Array.isArray(b) ? fzNum(b[3]) : fzNum(b && b.c)));
  const px = fzNum(r.px);
  if (px === null || closes.length < 21) return { ok: false, reason: "Leaders tag: unknown — too few candles for the IPO carve-out (c > ema10 > ema20)" };
  const ema10 = fzEmaLast(closes, 10);
  const ema20 = fzEmaLast(closes, 20);
  if (ema10 === null || ema20 === null) return { ok: false, reason: "Leaders tag: unknown — no ema10/ema20 available" };
  if (!(px > ema10 && ema10 > ema20)) return { ok: false, reason: `Leaders tag: no — c ${px} vs ema10 ${fzRs(ema10)} vs ema20 ${fzRs(ema20)} is not c > ema10 > ema20` };
  const av = fzNum(r.ipoBase && r.ipoBase.listedAvwap);
  if (av === null) return { ok: false, reason: "Leaders tag: unknown — no AVWAP from the listing day in this row" };
  if (!(px > av)) return { ok: false, reason: `Leaders tag: no — price ${fzRs(px)} is below the AVWAP from the listing day ${fzRs(av)}` };
  return { ok: true, reason: `Leaders tag: yes (IPO carve-out) — c > ema10 > ema20 and above the AVWAP from the listing day ${fzRs(av)}` };
}
// The tag the RS-leader cohort uses: the standard rule, or the IPO carve-out for
// a name with fewer than 200 listed sessions.
function leaderTag(row) {
  const ls = fzNum(row && row.listedSessions);
  if (ls !== null && ls < 200) return leaderTagCheckIpo(row);
  return leaderTagCheck(row);
}

// (1) RS leader — tight pause / reclaim.
function fzIsRsLeader(row, regime) {
  const r = row || {};
  const reg = fzRegime(regime);
  if (!leaderTag(r).ok) return false;
  const rs = fzNum(r.rs63Pctile);
  if (rs === null || rs < FZ_RULES.rsPctileMin) return false;
  const fam = r.planFamily || null;
  if (!fam) return false;
  if (FZ_RULES.leaderFamilies.indexOf(fam) >= 0) return true;
  // MA_PULLBACK / MA_RECLAIM enter only in BULL (barred in CHOP and BEAR)
  if (FZ_RULES.barredInWeakTape.indexOf(fam) >= 0) return (reg === "BULL");
  return false;
}

// (2) Young IPO — IPO base family (K1.2). The builder publishes the measured
// base (row.ipoBase); this reads it and applies the cohort gates.
function fzIsYoungIpo(row) {
  const r = row || {};
  if (r.ipo !== true) return false;
  if (!r.listed) return false;
  const ls = fzNum(r.listedSessions);
  if (ls === null || ls > FZ_RULES.ipoMaxListedSessions) return false;
  const b = r.ipoBase;
  if (!b || !b.measured) return false;
  if (fzNum(b.depth) === null) return false;
  if (b.depth > FZ_RULES.ipoMaxDepthPct) return false;             // bottom carving: not an IPO base
  if (fzNum(b.baseStartAfterListing) === null) return false;
  if (b.baseStartAfterListing > FZ_RULES.ipoBaseStartSessions) return false;
  if (fzNum(b.retracePct) === null || b.retracePct > FZ_RULES.ipoDayRetraceMaxPct) return false;
  const px = fzNum(r.px), adr = fzNum(r.adr20);
  if (b.pivot !== null && b.pivot !== undefined && px !== null && adr !== null && adr > 0) {
    const distAdr = (px - b.pivot) / b.pivot * 100 / adr;
    if (distAdr > FZ_RULES.ipoMaxPivotAdr) return false;           // more than 1 ADR above the pivot
  }
  return true;
}

// (3) Delayed EP — after the surge settles.
function fzIsDelayedEp(row) {
  const r = row || {};
  const e = r.epEvent;
  if (!e) return false;
  const age = fzNum(e.sessionsSince);
  if (age === null || age < FZ_RULES.epMinSessions || age > FZ_RULES.epMaxSessions) return false;
  if (e.edLowHeld !== true) return false;
  const qualityOk = typeof e.quality === "string" && FZ_RULES.epQualityVerified.indexOf(e.quality) >= 0;
  const verdictOk = typeof e.verdict === "string" && FZ_RULES.epVerdictVerified.indexOf(e.verdict) >= 0;
  const yoyOk = fzNum(e.epsYoy) !== null && e.epsYoy >= FZ_RULES.epEpsYoyMin &&
                fzNum(e.revYoy) !== null && e.revYoy >= FZ_RULES.epRevYoyMin;
  if (!(qualityOk || verdictOk || yoyOk)) return false;
  const gapOk = fzNum(e.gapPct) !== null && e.gapPct >= FZ_RULES.epGapMinPct;
  const dayOk = fzNum(e.firstDayPct) !== null && e.firstDayPct >= FZ_RULES.epFirstDayMinPct;
  if (!(gapOk || dayOk)) return false;
  return true;
}

// ONE call for the zone: the cohort a row belongs to, or null. A row can only
// be in one cohort (the first that holds, EP → RS leader → IPO — the same order
// the K4 tie-break uses when there is no DATA.edge).
function fzCohortOf(row, regime) {
  if (fzIsDelayedEp(row)) return "Delayed EP";
  if (fzIsRsLeader(row, regime)) return "RS leader";
  if (fzIsYoungIpo(row)) return "Young IPO";
  return null;
}
// The common gates every cohort shares (K1). `stopBand !== 'refuse'` is read as
// the stop-WIDTH refusal — the one refusal the plan's own geometry produces. The
// size-based refusals (liquidity cap, cost floor, no-size) depend on the app's
// capital settings, so they grade the card's SIZE row and never exclude a name
// from the zone; the builder's mirror (build_theme_matrix.py fz_common_gates)
// applies exactly the same reading, so the log and the screen cannot disagree.
function fzCommonGates(row) {
  const r = row || {};
  const adtv = fzNum(r.adtvCr);
  if (adtv === null || adtv < FZ_RULES.minAdtvCr) return { ok: false, why: `ADTV ${adtv === null ? "—" : scAdtv(adtv)} under the ₹${FZ_RULES.minAdtvCr}Cr gate` };
  if (r.isT2T === true) return { ok: false, why: "T2T (trade-to-trade) — cannot exit intraday" };
  if (r.circuit === "UC_RISK") return { ok: false, why: "locked circuit — the day's volume is not comparable" };
  const lv = scLevels(r);
  if (!lv) return { ok: false, why: "no plan (no pivot/stop in this row)" };
  const refusePct = (typeof REFUSE_STOP_PCT === "number") ? REFUSE_STOP_PCT : 25;
  const px = fzNum(r.px);
  const entryPx = (lv.entryState === "extended" || lv.entryState === "chase")
    ? (px !== null ? px : lv.pivot) : lv.pivot;
  if (!(entryPx > 0) || !(lv.stop > 0)) return { ok: false, why: "no plan (no pivot/stop in this row)" };
  if (lv.stopBand === "refuse") return { ok: false, why: lv.refuseReason || "the plan refused its own stop bands" };
  if (lv.stopBand === "wide") return { ok: false, why: `stop is ${lv.stopAdr === null ? "—" : lv.stopAdr.toFixed(1)} normal days wide — too wide for the five-name zone` };
  const stopPct = ((entryPx - lv.stop) / entryPx) * 100;
  if (stopPct > refusePct) return { ok: false, why: `stop is ${stopPct.toFixed(1)}% of price — over the ${refusePct}% refusal ceiling` };
  if (lv.entryState === "wait") return { ok: false, why: "price is past the chase band — entry state wait" };
  return { ok: true, why: "", lv: lv };
}

// ============================================================================
// K1.2 — IPO base types (Kedia). ONE classifier, pure, fed either by the
// builder's measurement (row.ipoBase) or by a synthetic series (the fixtures).
// `input`:
//   { listedSessions, highs[], lows[], closes[], opens?[], rmvR?[] (aligned to
//     the series, smoothed RMV), adr20, px, leftHigh, leftHighIdx, baseLow,
//     baseLowIdx, baseStartIdx, tightArea? {hi, lo, kind} }
// -> { type, admitted, depth, duration, vRecovery, pivot, pivotKind, pivotStop,
//      stopPct, act, why, caption }
// ============================================================================
function fzIpoClassify(input) {
  const I = input || {};
  const C = FZ_RULES.ipo;
  const highs = (I.highs || []).map(fzNum);
  const lows = (I.lows || []).map(fzNum);
  const closes = (I.closes || []).map(fzNum);
  const opens = (I.opens || []).map(fzNum);
  const n = Math.min(highs.length, lows.length, closes.length);
  const out = { type: "none", admitted: false, depth: null, duration: null, vRecovery: false,
                pivot: null, pivotKind: null, pivotStop: null, stopPct: null, act: null,
                why: "", caption: "" };
  if (n < 3) { out.why = "too few bars to measure a base"; return out; }

  const leftHighIdx = (I.leftHighIdx !== null && I.leftHighIdx !== undefined) ? I.leftHighIdx : null;
  const leftHigh = fzNum(I.leftHigh);
  if (leftHigh === null || leftHigh <= 0 || leftHighIdx === null) { out.why = "no left-side high in the measured window"; return out; }
  const baseStartIdx = (I.baseStartIdx !== null && I.baseStartIdx !== undefined) ? I.baseStartIdx : leftHighIdx + 1;
  let baseLowIdx = (I.baseLowIdx !== null && I.baseLowIdx !== undefined) ? I.baseLowIdx : null;
  if (baseLowIdx === null) {
    baseLowIdx = baseStartIdx;
    for (let i = baseStartIdx; i < n; i++) if (lows[i] !== null && (lows[baseLowIdx] === null || lows[i] < lows[baseLowIdx])) baseLowIdx = i;
  }
  const baseLow = fzNum(I.baseLow) !== null ? fzNum(I.baseLow) : lows[baseLowIdx];
  if (baseLow === null) { out.why = "no base low in the measured window"; return out; }
  const depth = (leftHigh - baseLow) / leftHigh * 100;
  const duration = (n - 1) - baseStartIdx;      // sessions from base start to today
  out.depth = fzRound(depth, 1);
  out.duration = duration;
  const ls = fzNum(I.listedSessions);

  // --- V-recovery flag (hard WATCH, never ACT) -----------------------------
  // depth >= 25% AND price rose from the base low to within 3% of the left-side
  // high in <= 5 sessions. Measured on closes (an intraday touch is not "rose").
  if (depth >= C.vRecoveryDepthMin) {
    const target = leftHigh * (1 - C.vRecoveryWithinPct / 100);
    for (let i = baseLowIdx; i < Math.min(n, baseLowIdx + C.vRecoverySessionsMax + 1); i++) {
      if (closes[i] !== null && closes[i] >= target) { out.vRecovery = true; break; }
    }
  }

  // --- ranges (bar-by-bar) -------------------------------------------------
  const rng = (i) => (highs[i] !== null && lows[i] !== null && highs[i] > 0) ? (highs[i] - lows[i]) : null;
  const insideBar = (i) => (i >= 1 && highs[i] !== null && lows[i] !== null && highs[i - 1] !== null && lows[i - 1] !== null &&
                            highs[i] <= highs[i - 1] && lows[i] >= lows[i - 1]);
  const upBar = (i) => (i >= 1 && closes[i] !== null && closes[i - 1] !== null && closes[i] > closes[i - 1]);

  // --- the tight area (entry pivot #1): >= 3 consecutive bars with rmvR <= 15,
  // or an inside bar, at the bottom or on the right side of the base. ---------
  let tight = null;
  const rmvR = Array.isArray(I.rmvR) ? I.rmvR.map(fzNum) : null;
  let run = 0, runStart = -1;
  for (let i = baseStartIdx; i < n; i++) {
    const tightBar = (rmvR && rmvR[i] !== null && rmvR[i] <= C.tightAreaRmvMax) || insideBar(i);
    if (tightBar) { if (run === 0) runStart = i; run += 1; } else { run = 0; runStart = -1; }
    if (run >= C.tightAreaBars && tight === null) {
      let hi = -Infinity, lo = Infinity;
      for (let k = runStart; k <= i; k++) { hi = Math.max(hi, highs[k]); lo = Math.min(lo, lows[k]); }
      tight = { hi: hi, lo: lo, start: runStart, end: i,
                kind: insideBar(i) && !(rmvR && rmvR[i] !== null && rmvR[i] <= C.tightAreaRmvMax) ? "inside bar" : "tight area" };
    }
  }
  // a single inside bar on the right side is also a tight area of one bar
  if (!tight) {
    for (let i = n - 1; i >= baseStartIdx; i--) {
      if (insideBar(i)) { tight = { hi: highs[i], lo: lows[i], start: i, end: i, kind: "inside bar" }; break; }
    }
  }

  // --- the seven types, first match wins ----------------------------------
  let type = "none", caption = "";
  // J-curve: listedSessions <= 7; bar-by-bar range contraction (each of the last
  // 3 ranges < the one before) and at least one inside bar.
  if (ls !== null && ls <= C.jCurveListedMax) {
    let contracting = true, anyInside = false;
    for (let i = Math.max(1, n - C.jCurveContractBars); i < n; i++) {
      const a = rng(i - 1), b = rng(i);
      if (a === null || b === null || !(b < a)) { contracting = false; break; }
    }
    for (let i = Math.max(1, n - 7); i < n; i++) if (insideBar(i)) anyInside = true;
    if (contracting && anyInside) {
      type = "J-curve";
      caption = "J-curve: tightening right after listing — pivot = inside-bar high";
    }
  }
  // IPO flag: 3+ up-days within the first 7 sessions, then a 5–7 bar flag holding
  // >= 50% of the up-move.
  if (type === "none" && ls !== null) {
    const first = Math.min(7, n);
    let ups = 0, firstUpIdx = null, lastUpIdx = null;
    for (let i = 1; i < first; i++) if (upBar(i)) { ups += 1; if (firstUpIdx === null) firstUpIdx = i; lastUpIdx = i; }
    if (ups >= C.flagUpDays && lastUpIdx !== null) {
      let moveLo = Infinity, moveHi = -Infinity;
      for (let i = Math.max(0, firstUpIdx - 1); i <= lastUpIdx; i++) { if (lows[i] !== null) moveLo = Math.min(moveLo, lows[i]); if (highs[i] !== null) moveHi = Math.max(moveHi, highs[i]); }
      const move = moveHi - moveLo;
      const flagBars = n - 1 - lastUpIdx;
      let flagLo = Infinity;
      for (let i = lastUpIdx + 1; i < n; i++) if (lows[i] !== null) flagLo = Math.min(flagLo, lows[i]);
      if (move > 0 && flagBars >= C.flagBarsMin && flagBars <= C.flagBarsMax && isFinite(flagLo) &&
          (moveHi - flagLo) / move * 100 <= (100 - C.flagHoldPct)) {
        type = "IPO flag";
        caption = "IPO flag after the listing run";
      }
    }
  }
  const vcpNow = fzVcp(closes, highs, lows, fzNum(I.adr20)).vcp;
  if (type === "none") {
    if (depth > C.deepDepthHi) { type = "Bottom carving"; caption = "Too deep for an IPO base — watch for an EP instead"; }
    else if (depth >= C.shallowDepthLo && depth <= C.shallowDepthHi && duration <= C.shallowNarrowDurationMax) { type = "Shallow & narrow"; caption = "Shallow & narrow — historically the most explosive type"; }
    else if (depth < C.shallowDepthHi && duration >= C.shallowWideDurationMin && duration <= C.shallowWideDurationMax && vcpNow) { type = "Shallow & wide"; caption = "Shallow & wide with contraction — the ideal type"; }
    else if (depth >= C.deepDepthLo && depth <= C.deepDepthHi && duration >= C.deepNarrowDurationMin && duration <= C.deepNarrowDurationMax) { type = "Deep & narrow"; caption = "Deep & narrow — needs clear contraction before entry"; }
    else if (depth >= C.deepDepthLo && depth <= C.deepDepthHi && duration > C.deepWideDurationMin && vcpNow) { type = "Deep & wide"; caption = "Deep & wide with contraction"; }
  }
  out.type = type;
  out.caption = caption;
  out.admitted = ["J-curve", "IPO flag", "Shallow & narrow", "Shallow & wide", "Deep & narrow", "Deep & wide"].indexOf(type) >= 0;

  // --- entry pivots, first that exists (K1.2) -----------------------------
  let pivot = null, pivotKind = null, pivotStop = null;
  if (tight) { pivot = tight.hi; pivotStop = tight.lo; pivotKind = "tight area (" + (tight.kind === "inside bar" ? "inside bar" : "low cheat") + ")"; }
  if (pivot === null && (type === "J-curve" || type === "IPO flag")) {
    for (let i = Math.max(1, n - 10); i < n; i++) {
      if (insideBar(i)) { pivot = highs[i]; pivotStop = lows[i]; pivotKind = "first inside bar"; break; }
    }
  }
  if (pivot === null) { pivot = leftHigh; pivotKind = "left-side high"; pivotStop = baseLow; }
  out.pivot = fzRound(pivot, 2);
  out.pivotKind = pivotKind;
  out.pivotStop = fzRound(pivotStop, 2);
  const stopPct = (pivot !== null && pivotStop !== null && pivot > 0) ? (pivot - pivotStop) / pivot * 100 : null;
  out.stopPct = fzRound(stopPct, 1);
  if (out.vRecovery) { out.act = "WATCH"; out.why = `V-shaped return from a deep base — high failure rate; wait for a tight area`; }
  else if (stopPct === null) { out.act = "WATCH"; out.why = "no measurable stop on this pivot"; }
  else if (stopPct <= C.stopActMaxPct) { out.act = "ACT"; out.why = `stop ${stopPct.toFixed(1)}% — inside the ${C.stopActMaxPct}% IPO limit`; }
  else { out.act = "WATCH"; out.why = `stop ${stopPct.toFixed(1)}% — wait for a tighter area`; }
  if (!out.admitted && !out.why) out.why = `not admitted: ${type} — ${caption}`;
  return out;
}

// ============================================================================
// K2 — ONE STATUS PER NAME. First match wins, top to bottom.
// ============================================================================
function fzVcp(closes, highs, lows, adr20) {
  const C = FZ_RULES;
  const n = Math.min(closes.length, highs.length, lows.length);
  const bars = C.vcpWindows * C.vcpWindowBars;
  const out = { vcp: false, r1: null, r2: null, r3: null, lowHeld: null, why: "" };
  if (n < bars) { out.why = `VCP needs ${bars} bars — this row carries ${n}`; return out; }
  const win = (k) => {
    let hi = -Infinity, lo = Infinity;
    for (let i = n - bars + k * C.vcpWindowBars; i < n - bars + (k + 1) * C.vcpWindowBars; i++) {
      if (highs[i] !== null) hi = Math.max(hi, highs[i]);
      if (lows[i] !== null) lo = Math.min(lo, lows[i]);
    }
    return { hi: hi, lo: lo, r: hi > 0 ? (hi - lo) / hi * 100 : null };
  };
  const w1 = win(0), w2 = win(1), w3 = win(2);
  out.r1 = fzRound(w1.r, 0); out.r2 = fzRound(w2.r, 0); out.r3 = fzRound(w3.r, 0);
  out.lowHeld = (isFinite(w3.lo) && isFinite(w2.lo)) ? (w3.lo >= w2.lo) : null;
  const a = fzNum(adr20);
  out.vcp = !!(w1.r !== null && w2.r !== null && w3.r !== null && w1.r > w2.r && w2.r > w3.r &&
               a !== null && a > 0 && w3.r <= C.vcpR3MaxAdr * a && out.lowHeld === true);
  out.why = out.vcp
    ? `VCP: ranges ${Math.round(w1.r)}% → ${Math.round(w2.r)}% → ${Math.round(w3.r)}%, low held at ₹${fzRs(w3.lo)}`
    : `VCP: no — ranges ${out.r1}% → ${out.r2}% → ${out.r3}%${out.lowHeld === false ? ", low not held" : ""}`;
  return out;
}
// `ctx` = { regime, lv } — lv is computeLevels(row) when the caller already has it.
function fzStatus(row, cohort, ctx) {
  const r = row || {};
  const o = ctx || {};
  const lv = o.lv || scLevels(r);
  const bars = fzBars(r);
  const closes = bars.map((b) => (Array.isArray(b) ? fzNum(b[3]) : fzNum(b && b.c)));
  const highs = bars.map((b) => (Array.isArray(b) ? fzNum(b[1]) : fzNum(b && b.h)));
  const lows = bars.map((b) => (Array.isArray(b) ? fzNum(b[2]) : fzNum(b && b.l)));
  const n = closes.length;
  const px = fzNum(r.px) !== null ? fzNum(r.px) : (n ? closes[n - 1] : null);
  const adr20 = fzNum(r.adr20);
  const pivot = lv ? lv.pivot : null;
  const C = FZ_RULES;

  // The close is already through the trigger, so tonight is a wait, whether or
  // not a re-arm level exists. A green "Breakout today" next to "wait for a
  // pullback" is two messages. The why-line names the re-arm when there is one.
  if (pivot !== null && px !== null && px > pivot) {
    const buyNow = fzBuyLevel(r, cohort, lv);
    const rearm = (buyNow && buyNow.level !== null && buyNow.level > px)
      ? ` Re-arm is above ₹${fzRs(buyNow.level)}.`
      : " Nothing un-crossed sits above the close.";
    return { status: "Extended — wait", tone: "caution", why: "The close is already through the trigger." + rearm };
  }
  // 1 · Breakout today — c > pivot today and c(−1) <= pivot. Unreachable once
  // the close is above the pivot (the wait rule above owns that case). Kept so
  // the ladder order stays readable against K2.
  if (pivot !== null && n >= 2 && px !== null && px > pivot && closes[n - 2] !== null && closes[n - 2] <= pivot) {
    return { status: "Breakout today", tone: "positive", why: `close ₹${fzRs(px)} above the pivot ₹${fzRs(pivot)} after yesterday's ₹${fzRs(closes[n - 2])}` };
  }
  // 2 · Trigger tomorrow — pastAdr between −0.5 and 0
  const pa = fzPastAdr(px, pivot, adr20);
  if (pa !== null && pa >= C.triggerTomorrowAdr[0] && pa <= C.triggerTomorrowAdr[1]) {
    return { status: "Trigger tomorrow", tone: "accent", why: `${Math.abs(pa).toFixed(2)} ADR below the trigger ₹${fzRs(pivot)} — within half a normal day` };
  }
  // 3 · VCP
  const v = fzVcp(closes, highs, lows, adr20);
  if (v.vcp) return { status: "VCP", tone: "accent", why: v.why };
  // 4 · Tightening — rmvR today <= 15 and the 5-bar average RMV has fallen >= 3 sessions
  const rmvR = fzNum(r.rmv);
  const rmvS = Array.isArray(r.rmvS) ? r.rmvS.map(fzNum) : null;
  let falling = 0;
  if (rmvS) {
    const tail = rmvS.filter((x) => x !== null).slice(-4);
    for (let i = 1; i < tail.length; i++) { if (tail[i] < tail[i - 1]) falling += 1; else falling = 0; }
  }
  if (rmvR !== null && rmvR <= C.tightenRmvMax && falling >= C.tightenFallSessions) {
    return { status: "Tightening", tone: "accent", why: `RMV ${rmvR} today and the 5-bar average has fallen ${falling} sessions` };
  }
  // 5 · Coiling — squeeze on and price above ema20S
  const ema20 = fzEmaLast(closes, 20);
  if (r.sqzOn === true && ema20 !== null && px !== null && px > ema20) {
    return { status: "Coiling", tone: "caution", why: `squeeze on, price ₹${fzRs(px)} above the 20 EMA ₹${fzRs(ema20)}` };
  }
  // 6 · Potential delayed EP
  if (cohort === "Delayed EP" && r.epEvent) {
    const e = r.epEvent;
    let baseHigh = fzNum(e.edHigh);
    for (let i = 0; i < n; i++) { /* the post-EP base high comes from the builder when it measured it */ }
    const postHigh = fzNum(e.postBaseHigh);
    const ref = Math.max(baseHigh === null ? -Infinity : baseHigh, postHigh === null ? -Infinity : postHigh);
    if (isFinite(ref) && px !== null) {
      const dist = (px - ref) / ref * 100;
      if (dist >= C.epNearPct[0] && dist <= C.epNearPct[1]) {
        return { status: "Potential delayed EP", tone: "accent", why: `price ${fzPctWord(dist)} from the post-EP reference ₹${fzRs(ref)} (earnings-day high ${baseHigh === null ? "—" : "₹" + fzRs(baseHigh)})` };
      }
    }
  }
  // 7 · Potential IPO base breakout — the builder's measured base record is the
  // source (ipoBase.measured / admitted / pivot / vRecovery); the UI never
  // re-measures a base from the 40-bar window it cannot see the start of.
  if (cohort === "Young IPO" && r.ipoBase && r.ipoBase.measured) {
    const b = r.ipoBase;
    if (b.admitted && b.pivot !== null && b.pivot !== undefined && !b.vRecovery) {
      const distAdr = (adr20 !== null && adr20 > 0 && px !== null) ? ((b.pivot - px) / b.pivot * 100) / adr20 : null;
      if (distAdr !== null && distAdr >= -1e-9 && distAdr <= C.ipoNearAdr) {
        return { status: "Potential IPO base breakout", tone: "accent",
                 why: `${b.type}, ${b.depth}% deep, ${b.duration} sessions · pivot: ${b.pivotKind} ₹${fzRs(b.pivot)}` };
      }
    }
  }
  // 8 · Pulling back (orderly) — 3+ down closes with rmvR <= 40 on each and no close below ema20S
  if (n >= 4 && ema20 !== null) {
    let down = 0, wide = false, below = false;
    for (let k = 1; k <= 3 && k < n; k++) {
      const i = n - k;
      if (closes[i] !== null && closes[i - 1] !== null && closes[i] < closes[i - 1]) down += 1; else break;
      const rv = rmvS ? rmvS[i] : rmvR;
      if (rv !== null && rv !== undefined && rv > C.pullbackRmvMax) wide = true;
      if (closes[i] !== null && closes[i] < ema20) below = true;
    }
    if (down >= C.pullbackDownCloses && !wide && !below) {
      return { status: "Pulling back (orderly)", tone: "ink-2", why: `${down} down closes, none wider than RMV ${C.pullbackRmvMax}, none below the 20 EMA ₹${fzRs(ema20)}` };
    }
  }
  // 9 · Extended — wait
  if (lv && lv.entryState === "chase") {
    return { status: "Extended — wait", tone: "caution", why: `${lv.distAdr === null ? "—" : lv.distAdr.toFixed(2)} ADR past the trigger — past the chase band` };
  }
  // 10 · Failed — drops tomorrow
  if (lv && lv.stop !== null && px !== null && px < lv.stop) {
    return { status: "Failed — drops tomorrow", tone: "negative", why: `close ₹${fzRs(px)} below the plan stop ₹${fzRs(lv.stop)}` };
  }
  return { status: "Watching", tone: "ink-2", why: "no rule of the ladder fires tonight" };
}
function fzStatusOrder() {
  return ["Breakout today", "Trigger tomorrow", "VCP", "Tightening", "Coiling", "Potential delayed EP",
          "Potential IPO base breakout", "Pulling back (orderly)", "Extended — wait", "Failed — drops tomorrow"];
}

// ============================================================================
// K4 — RANKING AND CAP
// ============================================================================
function fzEdgeVerdict(row, cohort, regime) {
  // DATA.edge[family][regime].policy when it exists and is APPROVED — otherwise
  // the doc's own fallback order (EP → RS leader → IPO, from the 2026-09-23 evidence).
  const famOf = { "Delayed EP": "EP", "RS leader": "RS", "Young IPO": "IPO" };
  try {
    if (typeof DATA !== "undefined" && DATA && DATA.edge) {
      const fam = famOf[cohort] || null;
      const reg = regime || fzRegime();
      const node = fam && DATA.edge[fam] && reg ? DATA.edge[fam][reg] : null;
      if (node && node.policy) return node.policy === "APPROVED" ? 1 : 0;
    }
  } catch (_) { /* no edge table in this payload — the fallback order stands */ }
  return { "Delayed EP": 3, "RS leader": 2, "Young IPO": 1 }[cohort] || 0;
}
function fzModifierScore(row, cohort) {
  // K1's EP quality modifiers (ranking inputs, never hard filters).
  const r = row || {};
  let s = 0;
  const adr = fzNum(r.adr20);
  if (adr !== null && adr >= 3 && adr <= 5) s += 1;
  const e = r.epEvent;
  if (e) {
    const rv = fzNum(e.reactionRvol);
    if (rv !== null && rv >= 2 && rv <= 5) s += 1;
    const dv = fzNum(e.deliveryPct);
    if (dv !== null && dv >= 35) s += 1;
  }
  void cohort;
  return s;
}
// The zone: cohort members only, gated, ranked, cut at the regime cap.
function fzSelect(rows, regime, opts) {
  const o = opts || {};
  const reg = fzRegime(regime);
  const cap = FZ_RULES.cap[reg] || FZ_RULES.cap.CHOP;
  const members = [];
  const outside = [];
  (rows || []).forEach((r) => {
    if (!r || r.etf) return;
    const cohort = fzCohortOf(r, reg);
    if (!cohort) { outside.push(r); return; }
    const g = fzCommonGates(r);
    if (!g.ok) { outside.push(r); return; }
    const lv = g.lv || scLevels(r);
    const st = fzStatus(r, cohort, { regime: reg, lv: lv });
    members.push({ row: r, sym: r.s, cohort: cohort, status: st.status, tone: st.tone, why: st.why, lv: lv, plan: r.fz || null });
  });
  const order = fzStatusOrder();
  const statusKey = (s) => { const i = order.indexOf(s); return i >= 0 ? i : 99; };   // an un-listed status sorts last
  members.sort((a, b) => {
    const ea = fzEdgeVerdict(a.row, a.cohort, reg), eb = fzEdgeVerdict(b.row, b.cohort, reg);
    if (ea !== eb) return eb - ea;
    const sa = statusKey(a.status), sb = statusKey(b.status);
    if (sa !== sb) return sa - sb;
    const ra = fzNum(a.row.rs63Pctile) === null ? -1 : a.row.rs63Pctile;
    const rb = fzNum(b.row.rs63Pctile) === null ? -1 : b.row.rs63Pctile;
    if (ra !== rb) return rb - ra;
    const ma = fzModifierScore(a.row, a.cohort), mb = fzModifierScore(b.row, b.cohort);
    if (ma !== mb) return mb - ma;
    const qa = fzNum(a.row.qScore) === null ? -1 : a.row.qScore;
    const qb = fzNum(b.row.qScore) === null ? -1 : b.row.qScore;
    if (qa !== qb) return qb - qa;
    const ta = fzNum(a.row.rmv) === null ? 999 : a.row.rmv;
    const tb = fzNum(b.row.rmv) === null ? 999 : b.row.rmv;
    return ta - tb;
  });
  const names = members.slice(0, cap);
  names.forEach((m, i) => { m.rank = i + 1; });
  return { regime: reg, cap: cap, names: names, members: members, more: members.length - names.length,
           rest: members.slice(cap).map((m) => m.sym), outside: outside.length, degraded: !!o.degraded };
}

// ============================================================================
// K3 — THE FOCUS CARD. Every number comes from computeLevels (lv) and
// row.epEvent / row.ipoBase; nothing is recomputed here for display.
// ============================================================================
function fzFiveDays(row) {
  const bars = fzBars(row);
  const n = bars.length;
  const out = { bars: [], ret: null, volRatio: null };
  if (n < 6) return out;
  const closes = bars.map((b) => (Array.isArray(b) ? fzNum(b[3]) : fzNum(b && b.c)));
  const vols = bars.map((b) => (Array.isArray(b) ? fzNum(b[4]) : fzNum(b && b.v)));
  for (let i = n - 5; i < n; i++) {
    if (i < 1 || closes[i] === null || closes[i - 1] === null || closes[i - 1] === 0) continue;
    out.bars.push({ i: i, pct: (closes[i] / closes[i - 1] - 1) * 100 });
  }
  if (out.bars.length === 5) out.ret = (closes[n - 1] / closes[n - 6] - 1) * 100;
  const v20 = vols.slice(Math.max(0, n - 20), n).filter((v) => v !== null);
  if (v20.length >= 5 && vols[n - 1] !== null) {
    const avg = v20.reduce((s, x) => s + x, 0) / v20.length;
    if (avg > 0) out.volRatio = vols[n - 1] / avg;
  }
  return out;
}
function fzRmvWord(v) {
  if (v === null || v === undefined || !isFinite(v)) return "—";
  if (v <= 10) return "very tight";
  if (v <= 15) return "tight";
  if (v <= 40) return "normal";
  return "wide";
}
// ── the decision logic (owner review 2026-09-23) ────────────────────────────
// "Breakout today" is a MEASUREMENT, not permission to act: in a BEAR tape with
// the buy trigger already crossed by the close, the honest reading is WATCH.
// The lamp is `<action word> · <live regime>`; the four states are Ready /
// Forming / Extended / Blocked and the K2 status word stays a sub-state line.
const FZ_LAMP_ACTION = { ready: "READY", forming: "WATCH", extended: "WATCH", blocked: "BLOCKED" };
function fzCrossedBuy(row, lv) {
  const px = fzNum(row && row.px);
  const pivot = fzNum(lv && lv.pivot);
  return (px !== null && pivot !== null && px > pivot);
}
// The next session's buy level — ALWAYS un-crossed relative to tonight's close.
// Below the trigger: the trigger itself. Already crossed: the base's own high
// (the payload's post-EP base high) when it sits above the close, else today's
// high; when neither does, no buy alert exists and the reason is stated.
function fzBuyLevel(row, cohort, lv) {
  const r = row || {};
  const px = fzNum(r.px);
  const pivot = fzNum(lv && lv.pivot);
  if (pivot === null) return { level: null, kind: null, why: "no trigger in this payload" };
  if (px === null || pivot > px) return { level: pivot, kind: "trigger", why: `the trigger ₹${fzRs(pivot)} sits above tonight's close` };
  const bars = fzBars(r);
  const last = bars.length ? bars[bars.length - 1] : null;
  const lastHigh = last ? (Array.isArray(last) ? fzNum(last[1]) : fzNum(last.h)) : null;
  const postHigh = (r.epEvent && fzNum(r.epEvent.postBaseHigh) !== null) ? fzNum(r.epEvent.postBaseHigh) : null;
  const ipoHigh = (r.ipoBase && fzNum(r.ipoBase.ipoDayHigh) !== null) ? fzNum(r.ipoBase.ipoDayHigh) : null;
  const ref = Math.max(postHigh === null ? -Infinity : postHigh, ipoHigh === null ? -Infinity : ipoHigh, lastHigh === null ? -Infinity : lastHigh);
  if (isFinite(ref) && ref > px) {
    const from = (postHigh !== null && ref === postHigh) ? "the post-EP base high" : (ipoHigh !== null && ref === ipoHigh ? "the IPO-day high" : "today's high");
    return { level: ref, kind: "re-arm", why: `the buy trigger ₹${fzRs(pivot)} is already crossed by tonight's close ₹${fzRs(px)} — the re-arm level is ${from}` };
  }
  return { level: null, kind: null, why: `the buy trigger ₹${fzRs(pivot)} is already crossed by tonight's close ₹${fzRs(px)} and nothing un-crossed sits above it — wait for a pullback` };
}
// The ENTRY line and the [Copy plan] text read this, so the clipboard and the
// card can never disagree (the clipboard is the truth the owner trades from).
function fzEntryLine(row, cohort, lv) {
  const r = row || {};
  if (!lv || fzNum(lv.pivot) === null) return "no trigger in this payload";
  const buy = fzBuyLevel(row, cohort, lv);
  const styleNames = { E1: "break entry", E2: "strong-close entry", E3: "retest entry" };
  const styleLead = (lv.entryStyle && styleNames[lv.entryStyle])
    ? `Style: ${lv.entryStyle} ${styleNames[lv.entryStyle]} (default for this tape · not validated). `
    : "";
  if (buy.kind === "trigger") {
    const rule = lv.styleNote || `Plan trigger: ₹${fzRs(lv.pivot)} next session.`;
    return `${styleLead}${rule}`;
  }
  if (buy.kind === "re-arm") {
    return `${styleLead}Not a buy tonight. The re-arm is above ₹${fzRs(buy.level)}.`;
  }
  return `${styleLead}Not a buy tonight. ${buy.why}`;
}
// One `Next condition:` line — what has to change before this name is an order.
function fzNextCondition(row, cohort, status, lv, regime) {
  const r = row || {};
  if (status === "Extended — wait") {
    const buy = fzBuyLevel(r, cohort, lv);
    if (buy && buy.kind === "re-arm") return `Next condition: not tonight. The re-arm is above ₹${fzRs(buy.level)}.`;
    return "Next condition: not tonight. It needs a pullback under the trigger before there is a buy.";
  }
  const lamp = fzLampState(r, cohort, status, lv, regime);
  if (lamp.state === "blocked") return `Next condition: none tonight — ${lamp.why}`;
  if (lamp.state === "extended") {
    const buy = fzBuyLevel(r, cohort, lv);
    if (buy.kind === "re-arm") return `Next condition: a close back under ₹${fzRs(lv.pivot)} (the trigger) or a re-arm above ₹${fzRs(buy.level)}`;
    return `Next condition: a pullback — ${buy.why}`;
  }
  if (lamp.state === "ready") return "Next condition: the market gates stay clear into the open";
  if (status === "VCP" || status === "Tightening") return "Next condition: the range keeps shrinking and volume stays under 1× until the break";
  if (status === "Coiling") return "Next condition: a close above the 20 EMA with volume";
  if (status === "Pulling back (orderly)") return "Next condition: the pullback holds above the 20 EMA";
  return "Next condition: the base keeps forming — no entry until the pivot is defined and un-crossed";
}
function fzLampState(row, cohort, status, lv, regime) {
  const r = row || {};
  if (!lv) return { state: "blocked", why: "no plan in this payload" };
  if (lv.stopBand === "refuse") return { state: "blocked", why: lv.refuseReason || "the plan refused its own stop bands" };
  const hz = Array.isArray(r.hazards) ? r.hazards : [];
  if (hz.indexOf("T2T") >= 0) return { state: "blocked", why: "trade-to-trade — no intraday exit" };
  const px = fzNum(r.px);
  if (fzCrossedBuy(r, lv)) {
    return { state: "extended", why: `the close ₹${fzRs(px)} is already above the buy trigger ₹${fzRs(lv.pivot)}` };
  }
  if (lv.entryState === "chase" || lv.entryState === "wait") {
    return { state: "extended", why: `price is ${lv.distAdr === null ? "—" : Math.abs(lv.distAdr).toFixed(2)} ADR past the trigger — past the chase band` };
  }
  if (lv.entryState === "at") {
    let gates = null;
    try { gates = fzCommonGates(r); } catch (_) { gates = null; }
    if (!gates || gates.ok) return { state: "ready", why: "price is at the trigger and the common gates pass" };
    return { state: "forming", why: `at the trigger, but a gate fails: ${gates.why}` };
  }
  return { state: "forming", why: status ? `K2 sub-state: ${status}` : "the base is still forming" };
}
// The ALERTS row: (1) the buy level — un-crossed or suppressed with the reason,
// (2) a warning level STRICTLY between the stop and the close, (3) the stop —
// below the close or suppressed with the reason. ONE line per alert; the exact
// text [Copy alerts] puts on the clipboard.
function fzAlerts(row, cohort, lv) {
  const r = row || {};
  const out = [];
  if (!lv) return out;
  const px = fzNum(r.px);
  const stop = fzNum(lv.stop);
  // 1 · the buy level
  const buy = fzBuyLevel(r, cohort, lv);
  if (buy.level !== null && (px === null || buy.level > px)) {
    out.push({ kind: buy.kind === "re-arm" ? "re-arm level" : "buy trigger", level: buy.level,
      text: `${r.s} · price crosses above ${Number(buy.level).toFixed(2)} · ${buy.kind === "re-arm" ? "re-arm level" : "buy trigger"}` });
  } else {
    out.push({ kind: "suppressed", level: null, text: `${r.s} · no buy alert — ${buy.why}` });
  }
  // 2 · the warning level: strictly between the stop and the close, or dropped
  //     with the reason (a warning below the stop can never warn in time)
  let warn = null, warnLabel = null, warnDropped = null;
  if (cohort === "Delayed EP" && r.epEvent && fzNum(r.epEvent.edHigh) !== null) { warn = fzNum(r.epEvent.edHigh); warnLabel = "earnings-day high"; }
  else if (cohort === "Young IPO" && r.ipoBase && fzNum(r.ipoBase.halfLine) !== null) { warn = fzNum(r.ipoBase.halfLine); warnLabel = "50% line"; }
  const inBand = (v) => (v !== null && px !== null && stop !== null && v > stop && v < px);
  if (warn !== null && !inBand(warn)) {
    const natural = warn, naturalLabel = warnLabel;
    const closes = fzBars(r).map((b) => (Array.isArray(b) ? fzNum(b[3]) : fzNum(b && b.c)));
    const e20 = fzEmaLast(closes, 20);
    if (inBand(e20)) { warn = e20; warnLabel = "20 EMA"; warnDropped = { natural: natural, naturalLabel: naturalLabel, used: "the 20 EMA" }; }
    else { warn = null; warnLabel = null; warnDropped = { natural: natural, naturalLabel: naturalLabel, used: null, e20: e20 }; }
  }
  if (warn !== null && inBand(warn)) {
    out.push({ kind: warnLabel || "warning", level: warn, text: `${r.s} · price crosses below ${Number(warn).toFixed(2)} · ${warnLabel || "warning level"}` });
  } else if (warnDropped) {
    const n = warnDropped;
    const bandTxt = `₹${fzRs(n.natural)} (${n.naturalLabel}) sits ${stop !== null && n.natural < stop ? "below the stop ₹" + fzRs(stop) : "outside the stop-to-close band"}${n.used ? ` — using ${n.used}` : ""}`;
    out.push({ kind: "warning dropped", level: null,
      text: `${r.s} · no warning alert — ${bandTxt}${n.used ? "" : (n.e20 !== null && n.e20 !== undefined ? ` and the 20 EMA ₹${fzRs(n.e20)} is outside it too` : " and no 20 EMA is measurable")}` });
  }
  // 3 · the stop — an alert only while it is still below the close
  if (stop !== null && px !== null && stop < px) {
    out.push({ kind: "stop", level: stop, text: `${r.s} · price crosses below ${Number(stop).toFixed(2)} · stop` });
  } else if (stop !== null && px !== null) {
    out.push({ kind: "suppressed", level: null, text: `${r.s} · no stop alert — the close ₹${fzRs(px)} is already below the stop ₹${fzRs(stop)}` });
  }
  return out;
}
function fzAlertsText(row, cohort, lv) {
  return fzAlerts(row, cohort, lv).map((a) => a.text).join("\n");
}
// WATCH: 2–3 conditions generated from the status (K3). The market line states
// the LIVE regime's own condition — never a regime that is not tonight's.
function fzMarketLine() {
  const reg = fzRegime();
  if (reg === "BEAR") return "Market state: BEAR (bear market). Plan rule: close in the upper half of the day's range and volume below 1×; no rules are relaxed.";
  if (reg === "CHOP") return "Market state: CHOP (sideways, uneven market). Plan rule: close in the upper half of the day's range; the volume-below-1× rule is relaxed.";
  if (reg === "BULL") return "Market state: BULL (rising market). Plan rule: close in the upper half of the day's range; the volume rule is relaxed.";
  return "Market state is unavailable in this data; the market condition cannot be stated.";
}
function fzWatchLines(row, cohort, status, lv) {
  const r = row || {};
  const out = [];
  const reg = fzRegime();
  if (status === "Extended — wait") {
    out.push("Do not buy it tonight. Wait for a pullback to the level in the entry line.");
  } else if (status === "VCP" || status === "Tightening") {
    out.push("The range should keep shrinking, on quieter than normal volume.");
  } else if (status === "Breakout today" || status === "Trigger tomorrow") {
    out.push("Want the close in the top half of the day's range.");
  }
  if (cohort === "Delayed EP" && r.epEvent && fzNum(r.epEvent.edHigh) !== null) {
    out.push(`A close under the earnings-day high ₹${fzRs(r.epEvent.edHigh)} ends the idea.`);
  } else if (cohort === "Young IPO" && r.ipoBase && fzNum(r.ipoBase.halfLine) !== null) {
    out.push(`A close under ₹${fzRs(r.ipoBase.halfLine)} ends the idea.`);
  } else if (cohort === "RS leader") {
    const closes = fzBars(r).map((b) => (Array.isArray(b) ? fzNum(b[3]) : fzNum(b && b.c)));
    const e20 = fzEmaLast(closes, 20);
    if (e20 !== null) out.push(`It should hold above ₹${fzRs(e20)}.`);
  }
  if (reg === "CHOP" || reg === "BULL") out.push("This tape does not also demand quiet volume.");
  else if (reg === "BEAR") out.push("Also want volume quieter than a normal day.");
  if (lv && fzNum(lv.stop) !== null) out.push(`A close under the stop ₹${fzRs(lv.stop)} drops it.`);
  return out.slice(0, 3);
}
// EXIT: DATA.edge[family][regime].policy when APPROVED; otherwise the regime
// default, LABELLED `default, not validated` (K3).
function fzExitLines(row, cohort, regime) {
  const reg = fzRegime(regime);
  const defaulted = { text: "", labelled: true };
  try {
    if (typeof DATA !== "undefined" && DATA && DATA.edge) {
      const famOf = { "Delayed EP": "EP", "RS leader": "RS", "Young IPO": "IPO" };
      const fam = famOf[cohort];
      const node = fam && DATA.edge[fam] ? DATA.edge[fam][reg] : null;
      if (node && node.policy === "APPROVED" && node.policyText) { defaulted.text = node.policyText; defaulted.labelled = false; }
    }
  } catch (_) { /* no edge table — the labelled default below */ }
  if (!defaulted.text) {
    if (cohort === "Young IPO") {
      defaulted.text = "Young IPO: sell half at the first close ≥ +20% or after 3 straight up days. For the rest, stop at the prior day's low. In bases, sell half at +15–20%; then use the 10/20 EMA as the trailing stop.";
    } else if (reg === "BULL") {
      defaulted.text = "Sell one-third at +2R. Then use the 10 EMA as the trailing stop. R is the entry-to-stop distance.";
    } else if (reg === "BEAR") {
      // the label names the LIVE regime — never a regime that is not tonight's
      defaulted.text = "Sell one-third at +1R. After a close above +1R, move the stop to entry. Then use the 10 EMA as the trailing stop. Exit if below +0.5R by day 3. In BEAR: do not add or enter above the trigger. R is the entry-to-stop distance.";
    } else {
      defaulted.text = "Sell one-third at +1R. After a close above +1R, move the stop to entry. Then use the 10 EMA as the trailing stop. Exit if below +0.5R by day 3 (CHOP). R is the entry-to-stop distance.";
    }
  }
  return defaulted;
}
function fzDropIf(row, lv, cohort) {
  const r = row || {};
  const out = [];
  if (lv && fzNum(lv.stop) !== null) out.push(`closes under ₹${fzRs(lv.stop)}`);
  out.push(`${FZ_RULES.dropSessions} sessions without triggering`);
  out.push(`status becomes \`Extended — wait\` for ${FZ_RULES.dropExtendedSessions} sessions`);
  void r; void cohort;
  return out;
}
function fzCatalystLine(row, cohort) {
  const r = row || {};
  if (cohort === "Delayed EP" && r.epEvent) {
    const e = r.epEvent;
    const q = e.quality ? `${e.quality} results` : "results quality unknown";
    return `${q} · EPS YoY ${fzPctWord(fzNum(e.epsYoy) === null ? null : e.epsYoy, 0)} · reaction ${fzPctWord(fzNum(e.gapPct), 1)} · ${e.sessionsSince} sessions`;
  }
  if (cohort === "Young IPO" && r.ipoBase) {
    const b = r.ipoBase;
    return `listed ${r.listedSessions} sessions ago · IPO-day range ₹${fzRs(b.ipoDayLow)}–₹${fzRs(b.ipoDayHigh)} · 50% line ₹${fzRs(b.halfLine)}`;
  }
  if (cohort === "RS leader") return `${r.patternName || "no pattern named"}${r.grp ? " · " + r.grp : ""}`;
  return "";
}
function fzBarsHtml(row) {
  const f = fzFiveDays(row);
  if (!f.bars.length) return `<span class="fz-bars-none">no candle window in this payload</span>`;
  const max = Math.max.apply(null, f.bars.map((b) => Math.abs(b.pct)).concat([0.01]));
  const bars = f.bars.map((b) => {
    const h = Math.max(2, Math.round(Math.abs(b.pct) / max * 16));
    const cls = b.pct >= 0 ? "fz-bar-up" : "fz-bar-dn";
    return `<span class="fz-bar ${cls}" style="height:${h}px" title="${fzPctWord(b.pct, 2)}"></span>`;
  }).join("");
  return `<span class="fz-bars"${scCopyAttr("fz-bars")}>${bars}</span>` +
    `<span class="fz-bars-num">${fzPctWord(f.ret, 1)}</span>` +
    `<span class="fz-bars-vol">vol ${f.volRatio === null ? "—" : f.volRatio.toFixed(1) + "×"} avg</span>`;
}
// The FZ card's chart options — the chart is the card's evidence, so it renders
// TALLER than the app's 64px mini chart (the owner's review, 2026-09-23): 160px
// of candles, the base shaded, the pivot/stop lines labelled with their ₹ values
// and today's candle highlighted. The MIN_CANDLE_* floors stay as a guard for
// every smaller surface.
const FZ_CHART_H = 160;
function fzBaseBand(row, lv) {
  const r = row || {};
  const hi = Math.max(
    (r.epEvent && fzNum(r.epEvent.postBaseHigh) !== null) ? fzNum(r.epEvent.postBaseHigh) : -Infinity,
    (r.ipoBase && fzNum(r.ipoBase.ipoDayHigh) !== null) ? fzNum(r.ipoBase.ipoDayHigh) : -Infinity,
    (lv && fzNum(lv.pivot) !== null) ? fzNum(lv.pivot) : -Infinity);
  const lo = (lv && fzNum(lv.stop) !== null) ? fzNum(lv.stop) : null;
  if (!isFinite(hi) || lo === null || !(hi > lo)) return null;
  return { hi: hi, lo: lo };
}
function fzCardChartOpts(entry) {
  const e = entry || {};
  return { height: FZ_CHART_H, baseBand: fzBaseBand(e.row, e.lv), highlightLast: true };
}
// The collapsed card's sub-state line: the cohort's own reading, then the K2
// status word as a SUB-STATE (it is a measurement, never the headline).
function fzSubState(r, cohort, status) {
  const q = (cohort === "Delayed EP" && r.epEvent && r.epEvent.quality) ? `${r.epEvent.quality} EP` : cohort;
  return `${q} · RS ${fzRs(r.rs63Pctile, 0)}`;
}
// The target in the card's own words — ONE reader for the card, the clipboard
// and (through planTargetState) every other surface.
function fzTargetLine(lv) {
  if (!lv) return "no plan in this payload";
  const st = (typeof window.planTargetState === "function") ? window.planTargetState(lv) : null;
  if (st && st.state === "passed") return `₹${fzRs(lv.target)} — target already passed; reward-to-risk unavailable`;
  if (lv.target === null || lv.target === undefined) return "no target — none published";
  return `₹${fzRs(lv.target)}${(st && st.rr !== null) ? ` (${st.rr.toFixed(1)}R)` : ""}`;
}
function fzCardHtml(entry, opts) {
  const o = opts || {};
  const e = entry || {};
  const r = e.row || {};
  const lv = e.lv || null;
  const cohort = e.cohort;
  // A5: the card's own voice follows the screen's Words / Numbers switch — the
  // words voice never prints `ADR`.
  const words = (function () { try { return SC_IS_BEGINNER(o.mode || scMode()); } catch (_) { return false; } })();
  const reg = fzRegime(o.regime);
  const px = fzNum(r.px);
  const chg = fzNum(r.c);
  const lamp = fzLampState(r, cohort, e.status, lv, reg);
  const lampWord = e.status === "Extended — wait" ? "WAIT"
    : (e.status === "Failed — drops tomorrow" ? "DROP" : (FZ_LAMP_ACTION[lamp.state] || "WATCH"));
  const lampTxt = `${lampWord} · ${reg || "—"}`;
  const alerts = fzAlerts(r, cohort, lv);
  const exit = fzExitLines(r, cohort, o.regime);
  const rmv = fzNum(r.rmv);
  /* V1-C (2026-10-07, amateur-comprehension pass): this is the Focus Zone card's own
     size sentence and it was a four-part middle-dot chain, so "possible loss" arrived
     with no verb and no full stop. Same four facts, same order, same numbers — now
     sentences. The ALIGNED `SIZE    …` block further down this file keeps its dots on
     purpose: that block is a fixed-column readout, not prose. */
  const size = (lv && lv.shares !== null && lv.shares !== undefined && lv.shares > 0)
    ? `${lv.shares} shares. Possible loss ₹${Math.round(lv.riskRupees).toLocaleString("en-IN")} if the stop hits. ₹${Math.round(lv.shares * lv.entryPrice).toLocaleString("en-IN")} committed. ${window.planSizingInputsLine(lv)}`
    : (lv ? `No size — ${lv.refuseReason || "the risk budget buys less than one share"}. ${window.planSizingInputsLine(lv)}` : "No plan in this payload.");
  const entryLine = fzEntryLine(r, cohort, lv);
  const stopLine = (lv && fzNum(lv.stop) !== null)
    ? `₹${fzRs(lv.stop)}${cohort === "Delayed EP" && r.epEvent ? " (earnings-day low)" : ""} · ${fzNum(lv.stopPct) === null ? "—" : lv.stopPct.toFixed(1) + "%"} · ${fzNum(lv.stopAdr) === null ? "—" : lv.stopAdr.toFixed(1) + (words ? " normal days' moves" : " ADR")} · ${lv.stopBand === "wide" ? "wide" : "normal"} · ₹${fzRs(lv.riskPerShare)}/share at risk`
    : "no stop in this payload";
  // the target, through the ONE passed-target reader (owner review 2026-09-23):
  // BLUESTONE's ₹911 sits below its ₹930.40 entry — `target already passed`.
  const targetLine = fzTargetLine(lv);
  const stopShort = (lv && fzNum(lv.stopPct) !== null)
    ? `Stop ${lv.stopPct.toFixed(0)}% · ${lv.stopBand === "wide" ? "WIDE" : "NORMAL"}${fzNum(lv.stopAdr) === null ? "" : (words ? ` · ${lv.stopAdr.toFixed(1)} normal days' moves` : ` · ${lv.stopAdr.toFixed(1)} ADR`)}`
    : "no measurable stop in this payload";
  const statusTone = { positive: "pos", accent: "acc", caution: "cau", negative: "neg", "ink-2": "ink" }[e.tone] || "ink";
  const hdr = `<div class="fz-hd">` +
    `<span class="fz-rank">${e.rank || 1}</span>` +
    `<span class="fz-sym"${scCopyAttr("fz-sym")}>${scEsc(r.s)}</span>` +
    `<span class="fz-px num">₹${px === null ? "—" : px.toFixed(2)}</span>` +
    `<span class="fz-chg num ${chg >= 0 ? "up" : "dn"}">${fzPctWord(chg, 1)}</span>` +
    `<span class="fz-lamp fz-lamp-${lamp.state}" data-state="${lamp.state}" title="${scEsc(`${lampTxt} — ${lamp.why}`)}"${scCopyAttr("fz-lamp", lampTxt)}>${scEsc(lampTxt)}</span>` +
    `</div>`;
  const sub = `<div class="fz-sub"${scCopyAttr("fz-sub")}>` +
    `<span class="fz-sub-cohort">${scEsc(fzSubState(r, cohort, e.status))}</span>` +
    `<span class="fz-sub-status fz-st-${statusTone}"${scCopyAttr("fz-status")}>${scEsc(e.status)}</span>` +
    `</div>`;
  const cat = fzCatalystLine(r, cohort);
  const watch = fzWatchLines(r, cohort, e.status, lv);
  const next = fzNextCondition(r, cohort, e.status, lv, reg);
  const five = fzFiveDays(r);
  const fiveBars = five.bars.map((b) => {
    const h = Math.max(3, Math.min(16, Math.round(Math.abs(b.pct) * 2)));
    return `<i class="fz-d5 ${b.pct >= 0 ? "up" : "dn"}" style="height:${h}px" title="${b.pct.toFixed(2)}%"></i>`;
  }).join("");
  const fiveLine = `Last 5 days: ${five.bars.length ? "" : "not enough closes"} ${fzPctWord(five.ret, 1)} · vol ${five.volRatio === null ? "—" : five.volRatio.toFixed(1) + "×"} avg · RMV ${rmv === null ? "—" : rmv} (${fzRmvWord(rmv)})`;
  const planId = `fz-plan-${String(r.s || "x").replace(/[^A-Za-z0-9]/g, "")}`;
  const rowHtml = (lab, key, val) => `<div class="fz-row"><span class="fz-lab"${scCopyAttr(key)}>${lab}</span><span class="fz-val">${val}</span></div>`;
  return `<div class="fz-card" data-sym="${scEsc(r.s)}" data-state="${lamp.state}" data-status="${scEsc(e.status)}">` +
    hdr +
    sub +
    (cat ? `<div class="fz-cat"${scCopyAttr("fz-catalyst")}>${scEsc(cat)}</div>` : "") +
    `<div class="fz-five"${scCopyAttr("fz-fiveday")}><span class="fz-d5s">${fiveBars}</span> ${scEsc(fiveLine)}</div>` +
    `<div class="fz-chart" data-fz-chart="1"></div>` +
    `<div class="fz-next" id="${planId}-next"${scCopyAttr("fz-next")}>${scEsc(next)}</div>` +
    rowHtml("WATCH", "fz-watch", watch.map((w) => scEsc(w)).join("<br>")) +
    `<div class="fz-row fz-alerts"><span class="fz-lab"${scCopyAttr("fz-alerts")}>ALERTS</span><span class="fz-val">${alerts.map((a) => scEsc(a.text.split(" · ").slice(1).join(" · "))).join(" · ")}</span>` +
      `<button type="button" class="fz-btn" data-fz-copy="alerts">Copy alerts</button></div>` +
    rowHtml("ENTRY", "fz-entry", scEsc(entryLine)) +
    rowHtml("STOP", "fz-stop", scEsc(stopLine)) +
    rowHtml("SIZE", "fz-size", scEsc(size)) +
    rowHtml("EXIT", "fz-exit", `${scEsc(exit.text)}${exit.labelled ? ` <span class="fz-def"${scCopyAttr("fz-exit-default")}>default, not validated</span>` : ""}`) +
    rowHtml("DROP IF", "fz-dropif", fzDropIf(r, lv, cohort).map(scEsc).join(" · ")) +
    `<div class="fz-ft">` +
      `<button type="button" class="fz-btn" data-fz-copy="plan">Copy plan</button>` +
      `<button type="button" class="fz-btn" data-fz-copy="alerts">Copy alerts</button>` +
      `<button type="button" class="fz-btn" data-fz-watch="1">Watch</button>` +
      `<button type="button" class="fz-btn" data-fz-skip="1">Skip</button>` +
      `<span class="fz-in-zone"${scCopyAttr("fz-inzone")}>in zone: day ${o.inZoneDay === null || o.inZoneDay === undefined ? 1 : o.inZoneDay}</span>` +
    `</div>` +
    `</div>`;
}
function fzPlanText(entry, opts) {
  const o = opts || {};
  const e = entry || {};
  const r = e.row || {};
  const lv = e.lv || null;
  const lines = [];
  lines.push(`${e.rank || 1}  ${r.s}  ₹${fzNum(r.px) === null ? "—" : fzNum(r.px).toFixed(2)}  ${fzPctWord(fzNum(r.c), 1)}   [${e.status}]   ${e.cohort} · RS ${fzRs(r.rs63Pctile, 0)}`);
  const cat = fzCatalystLine(r, e.cohort);
  if (cat) lines.push(cat);
  const f = fzFiveDays(r);
  if (f.bars.length) lines.push(`Last 5 days: ${f.bars.map((b) => fzPctWord(b.pct, 2)).join(" ")}   ${fzPctWord(f.ret, 1)}   vol ${f.volRatio === null ? "—" : f.volRatio.toFixed(1) + "×"} avg   RMV ${fzNum(r.rmv) === null ? "—" : r.rmv} (${fzRmvWord(fzNum(r.rmv))})`);
  lines.push(`WATCH   ${fzWatchLines(r, e.cohort, e.status, lv).join(" · ")}`);
  lines.push(`ALERTS  ${fzAlerts(r, e.cohort, lv).map((a) => a.text.split(" · ").slice(1).join(" · ")).join(" · ")}`);
  if (lv && fzNum(lv.pivot) !== null) lines.push(`ENTRY   ${fzEntryLine(r, e.cohort, lv)}`);
  if (lv && fzNum(lv.stop) !== null) lines.push(`STOP    ₹${fzRs(lv.stop)} · ${lv.stopPct.toFixed(1)}% · ${lv.stopAdr === null ? "—" : lv.stopAdr.toFixed(1) + " ADR"} · ${lv.stopBand} · ₹${fzRs(lv.riskPerShare)}/share at risk`);
  if (lv) lines.push(`TARGET  ${fzTargetLine(lv)}`);
  if (lv) lines.push(`SIZE    ${lv.stopBand === "refuse" ? `withheld — ${lv.refuseReason}` : `${lv.shares} shares · possible loss ₹${Math.round(lv.riskRupees).toLocaleString("en-IN")} if stop hits · ₹${Math.round(lv.shares * lv.entryPrice).toLocaleString("en-IN")} committed`} · ${window.planSizingInputsLine(lv)}`);
  const exit = fzExitLines(r, e.cohort, o.regime);
  lines.push(`EXIT    ${exit.text}${exit.labelled ? " (default, not validated)" : ""}`);
  lines.push(`DROP IF ${fzDropIf(r, lv, e.cohort).join(" · ")}`);
  lines.push("Levels, not fills: an order at a level is not a guaranteed execution.");
  return lines.join("\n");
}

// ============================================================================
// K5 — the upcoming-days strip · K6 — the zone header line
// ============================================================================
function fzStrip(zone) {
  const tomorrow = [], thisWeek = [];
  (zone.names || []).forEach((m) => {
    const px = fzNum(m.row.px), adr = fzNum(m.row.adr20);
    const lv = m.lv;
    const near = (lv && fzNum(lv.pivot) !== null && px !== null && adr !== null && adr > 0)
      ? ((lv.pivot - px) / lv.pivot * 100) / adr : null;
    if (m.status === "Breakout today" || m.status === "Trigger tomorrow" ||
        (m.status.indexOf("Potential") === 0 && near !== null && near <= FZ_RULES.gapSkipAdr)) {
      tomorrow.push(`${m.sym}${lv && fzNum(lv.pivot) !== null ? ` (trigger ₹${fzRs(lv.pivot)})` : ""}`);
    } else if (m.status === "VCP" || m.status === "Tightening" || m.status === "Coiling") {
      thisWeek.push(m.sym);
    }
  });
  const parts = [];
  if (tomorrow.length) parts.push(`Tomorrow: ${tomorrow.join(", ")}`);
  if (thisWeek.length) parts.push(`This week if tightening continues: ${thisWeek.join(", ")}`);
  return parts.join(" · ");
}
function fzZoneHeader(zoneRec) {
  const z = zoneRec || {};
  const h = z.header || null;
  if (!h || h.n === undefined || h.n === null) return "";
  if (h.n < FZ_RULES.minForJudge) return `Zone record since ${h.since || "—"}: too early to judge (only ${h.n} so far)`;
  return `Zone record since ${h.since}: ${h.n} names · ${h.triggered} triggered · ${h.above1r} above +1R · ${h.stopped} stopped · avg ${h.avgR === null || h.avgR === undefined ? "—" : (h.avgR >= 0 ? "+" : "") + Number(h.avgR).toFixed(2) + "R"} at 10 days`;
}
function fzEmptyLine(zone) {
  const rest = (zone.members || []).filter((m) => (zone.names || []).indexOf(m) < 0);
  const closest = rest.length ? rest[0] : null;
  return "Nothing high-confidence for tomorrow. In a CHOP tape that is a normal answer." +
    (closest ? ` Closest: ${closest.sym} — ${closest.status}, needs ${closest.why}` : "");
}

// The one entry point the app calls: the zone for tonight's payload.
function fzZone(rows, regime, opts) {
  const zone = fzSelect(rows, regime, opts);
  zone.strip = fzStrip(zone);
  return zone;
}
// The clipboard payloads (exact text the probe re-reads).
function fzCopyAlertsText(entry) { return fzAlertsText(entry.row, entry.cohort, entry.lv); }
function fzCopyPlanText(entry, opts) { return fzPlanText(entry, opts); }

// The FZ surface, exported for the probe (Node) and for app.js.
if (typeof window !== "undefined") {
  window.SatMapsFZ = {
    rules: FZ_RULES, fzRules: fzRules,
    isLeader: isLeader, leaderTag: leaderTag, leaderTagReason: leaderTagReason,
    fzIsRsLeader: fzIsRsLeader, fzIsYoungIpo: fzIsYoungIpo, fzIsDelayedEp: fzIsDelayedEp,
    fzCohortOf: fzCohortOf, fzCommonGates: fzCommonGates,
    fzIpoClassify: fzIpoClassify, fzVcp: fzVcp, fzStatus: fzStatus, fzStatusOrder: fzStatusOrder,
    fzSelect: fzSelect, fzZone: fzZone, fzStrip: fzStrip, fzZoneHeader: fzZoneHeader, fzEmptyLine: fzEmptyLine,
    fzFiveDays: fzFiveDays, fzAlerts: fzAlerts, fzAlertsText: fzAlertsText, fzCopyAlertsText: fzCopyAlertsText,
    fzCopyPlanText: fzCopyPlanText, fzCardHtml: fzCardHtml, fzPlanText: fzPlanText,
    fzExitLines: fzExitLines, fzWatchLines: fzWatchLines, fzDropIf: fzDropIf, fzCatalystLine: fzCatalystLine,
    fzPastAdr: fzPastAdr, fzBars: fzBars, fzEmaLast: fzEmaLast,
    // owner review 2026-09-23: the decision board
    fzLampState: fzLampState, fzLampAction: FZ_LAMP_ACTION, fzBuyLevel: fzBuyLevel, fzCrossedBuy: fzCrossedBuy,
    fzEntryLine: fzEntryLine, fzNextCondition: fzNextCondition, fzMarketLine: fzMarketLine,
    fzBaseBand: fzBaseBand, fzCardChartOpts: fzCardChartOpts, fzChartH: FZ_CHART_H, fzSubState: fzSubState,
  };
}

// ============================================================================
// PART A — THE SETUPS SCREEN'S OWN HELPERS (plan 3 P3-10 … P3-21; uplift Part A)
// ----------------------------------------------------------------------------
// The radar's three buckets, its summary line, the per-row sentence, the family
// tags with their edge chips and the portfolio heat all read the SAME numbers
// every other surface reads: computeLevels(row) and the payload. Nothing here
// recomputes a level (R5) and nothing here invents a number: an absent reading is
// named, never guessed.
// ============================================================================

// ── A6 · the family tags: ONE table (plan family → tag + hover explainer) ────
// The explainers are uplift A6's table, verbatim. `key` is the copy-registry key
// (ui/js/copy.js) so the tag's own hover and the registry can never drift apart.
const PA_TAGS = [
  { key: "pa-tag-ipo-base", label: "IPO base", why: "new listing breaking out of its first sideways range", families: ["IPO_BREAKOUT", "IPO_SETUP", "IPO"] },
  { key: "pa-tag-ma-pullback", label: "MA pullback", why: "strong stock dipping to its 10/20-day average", families: ["MA_PULLBACK"] },
  { key: "pa-tag-coiling-squeeze", label: "Coiling squeeze", why: "range tightening, breakout pending", families: ["SQUEEZE"] },
  { key: "pa-tag-earnings-episodic", label: "Earnings / episodic", why: "big news gap; buying the first days after it", families: ["EP_EVENT", "EP_DELAYED", "EP_AHEAD", "DAY1_EP", "DELAYED_EP", "UNVERIFIED", "EP"] },
  { key: "pa-tag-base-on-base", label: "Base on base", why: "second base built on top of an earlier one", families: ["BASE_ON_BASE", "FLAT_BASE_CHEAT"] },
  { key: "pa-tag-reclaim", label: "Reclaim", why: "back above a level it lost", families: ["HVC_RECLAIM", "MA_RECLAIM", "UNDERCUT_RALLY", "AVWAP_PP"] },
];
function paTagFor(family) {
  if (!family) return null;
  for (const t of PA_TAGS) { if (t.families.indexOf(family) >= 0) return t; }
  return null;
}
// Every tag the row's own setups earn, in the table's order, once each.
function paFamilyTags(row) {
  const setups = (row && Array.isArray(row.setups)) ? row.setups.filter(Boolean) : [];
  const out = [];
  PA_TAGS.forEach((t) => { if (setups.some((f) => t.families.indexOf(f) >= 0)) out.push(t); });
  return out;
}
// The plan family the row is planned as (the A11 mapping key).
function paPlanFamily(row) {
  const r = row || {};
  return r.planFamily || (Array.isArray(r.setups) && r.setups.length ? r.setups[0] : null);
}

// ── A11 · the edge chips ────────────────────────────────────────────────────
// THE MAPPING TABLE. Probed first (tools/pa_probe.cjs --payload): the artifact's
// DATA.outcomes.families carries exactly these eight keys — the plan-family
// vocabulary itself — so the mapping is the identity for the eight and every
// other family is UNMAPPED and says so. No key is guessed: a family that is not
// in this table shows `no history for this setup type`.
const PA_FAMILY_OUTCOME_KEY = {
  IPO_SETUP: "IPO_SETUP",
  IPO_BREAKOUT: "IPO_BREAKOUT",
  DELAYED_EP: "DELAYED_EP",
  EP_DELAYED: "EP_DELAYED",
  DAY1_EP: "DAY1_EP",
  SQUEEZE: "SQUEEZE",
  MA_PULLBACK: "MA_PULLBACK",
  UNVERIFIED: "UNVERIFIED",
};
function paOutcomes() {
  try {
    if (typeof DATA !== "undefined" && DATA && DATA.outcomes && DATA.outcomes.families) return DATA.outcomes;
  } catch (_) { /* no payload — no chips */ }
  return null;
}
function paOutcomeFor(family) {
  const o = paOutcomes();
  if (!o) return null;                                        // no table at all
  const key = PA_FAMILY_OUTCOME_KEY[family] || null;
  if (!key) return { unmapped: true, family };
  const rec = o.families ? o.families[key] : null;
  if (!rec || typeof rec.n !== "number") return { unmapped: true, family };
  return { key, n: rec.n, win: rec.win, winPct: rec.winPct };
}
// `hit 11% (n=25,861)` · n < 100 → `too few to judge (n=42)`, no percentage ·
// an unmapped family → no chip at all (fix 2026-09-26: this was firing on 22
// radar rows as visible dev-jargon; an unmapped family means the outcomes
// table simply has no entry to show, not a fact worth a chip).
function paEdgeChip(rec) {
  if (!rec) return null;
  if (rec.unmapped) return null;
  const nTxt = Number(rec.n).toLocaleString("en-IN");
  if (rec.n < 100) return { text: `too few to judge (n=${nTxt})`, tone: "none", n: rec.n, winPct: rec.winPct };
  const pct = (typeof rec.winPct === "number" && isFinite(rec.winPct)) ? `${rec.winPct}%` : "—";
  return { text: `hit ${pct} (n=${nTxt})`, tone: (typeof rec.winPct === "number" && rec.winPct < 20) ? "caution" : "plain", n: rec.n, winPct: rec.winPct };
}
// The A11 hover sentence, verbatim, plus the payload's own definition as the
// source line (the number is only as good as the rule behind it).
const PA_CHIP_WHY = "\"hit\" = closed above the entry 3 days later and did not break the base low within 5 days. Measured with the older base-high entry, not tonight's plan levels.";
function paEdgeChipHtml(family) {
  const chip = paEdgeChip(paOutcomeFor(family));
  if (!chip) return "";
  const src = (function () { try { const o = paOutcomes(); return (o && o.definition) ? ` · ${o.definition}` : ""; } catch (_) { return ""; } })();
  const key = chip.tone === "none" ? "pa-chip-none" : "pa-chip";
  return `<span class="pa-chip pa-chip-${chip.tone} num"${scCopyAttr(key, chip.text)} title="${scEsc(`${PA_CHIP_WHY}${src}`)}">${scEsc(chip.text)}</span>`;
}
// One tag + its chip (the chip belongs to the tag's family, so a row with two
// families carries two honest readings, never a blended one).
function paTagHtml(tag, family) {
  if (!tag) return "";
  const fam = family || (tag.families.length ? tag.families[0] : null);
  return `<span class="pa-tag"${scCopyAttr(tag.key)} title="${scEsc(`${tag.why} · ${fam || "family"} — edge measured on the older base-high entry`)}">` +
    `${scEsc(tag.label)}${paEdgeChipHtml(fam)}</span>`;
}
// The row's tags, each with its own chip.
function paTagPlainHtml(tag) {
  if (!tag) return "";
  return `<span class="pa-tag"${scCopyAttr(tag.key)} title="${scEsc(tag.why)}">${scEsc(tag.label)}</span>`;
}
// F7: the edge chip follows planFamily only. Other setups[] tags stay tags
// and never grow a chip of their own.
function paTagsHtml(row) {
  const r = row || {};
  const tags = paFamilyTags(r);
  if (!tags.length) return "";
  const planFam = r.planFamily || null;
  return tags.map((t) => {
    if (planFam && t.families.indexOf(planFam) >= 0) return paTagHtml(t, planFam);
    return paTagPlainHtml(t);
  }).join("");
}

// ── A4 · one plain sentence per row ─────────────────────────────────────────
// Every number comes from computeLevels(row). `numbers` is returned beside the
// text so the probe can compare the sentence against the plan field by field.
function paPx(v) {
  const n = (typeof v === "number" && isFinite(v)) ? v : null;
  if (n === null) return "—";
  const s = n.toFixed(2);
  return s.replace(/\.?0+$/, "");
}
function paRupees(v) {
  const n = (typeof v === "number" && isFinite(v)) ? v : null;
  return n === null ? "—" : Math.round(n).toLocaleString("en-IN");
}
function paSentence(row, lv, bucket, words) {
  const r = row || {};
  const w = words === true;
  // A5: the words voice never prints the jargon a refusal reason carries
  // (`ADTV`, `turnover`, `round-trip`) — the same reading in plain words.
  const wordify = (t) => String(t || "")
    .replace(/ADTV cap/g, "traded-volume cap")
    .replace(/no 20-day turnover/g, "no traded volume")
    .replace(/round-trip costs/g, "in-and-out costs");
  const out = { text: "", numbers: null, kind: null };
  if (!lv) {
    out.text = "no plan in this payload — nothing to buy at a stated price";
    out.kind = "noplan";
    return out;
  }
  if (bucket === "ready") {
    const target = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target) : null;
    // P3-84/P3-61: the tail states the target's TRUE state — a passed target
    // never prints a positive ratio; a thin-overhead target says so.
    const tState = (typeof window.planTargetState === "function") ? window.planTargetState(lv) : { state: "live", rr: lv.rr };
    const src = (typeof window.planTargetSourceWord === "function") ? window.planTargetSourceWord(lv) : null;
    const rrTxt = (tState.state === "live" && tState.rr !== null && isFinite(tState.rr)) ? tState.rr.toFixed(1) : "—";
    const rrNum = (tState.state === "live" && tState.rr !== null && isFinite(tState.rr)) ? Number(tState.rr) : null;
    // Owner-gate defect 1c: a 6R+ swing target on a name sitting a fraction
    // of a percent below the trigger is implausible for the maths this row
    // states (not fabricated — the plan engine's own number — just not a
    // credible ROW claim). The row omits the target clause once rr > 5; the
    // maths itself is unchanged and the target/rr stay in `out.numbers`
    // below and in the drawer (scRewardHtml/scPlanBlock), each with its
    // basis (ADR projection / measured move / prior swing high).
    const omitTarget = rrNum !== null && rrNum > 5;
    const tail = tState.state === "passed" ? "target already passed; reward-to-risk unavailable"
      : omitTarget ? ""
      : target !== null
        ? (lv.rrShortfall === true ? `target ₹${paPx(target)}${src ? ` (${src})` : ""} (thin overhead: best target only ${rrTxt}R)`
          : `target ₹${paPx(target)}${src ? ` (${src})` : ""} (${rrTxt}R)`)
        : (lv.targetFlag === "no-overhead" ? "no overhead level found above the entry"
          : lv.targetFlag === "unadjusted" ? (lv.targetReason || "prior high looks unadjusted — no target")
          : "no target (no prior high or base range)");
    // P3-85: the published buy level never sits at or below the close. The ONE
    // reader decides: the trigger while it is un-crossed, the un-crossed re-arm
    // level once the close has crossed it, or the crossed state itself.
    const buy = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lv) : null;
    const crossed = !!(buy && buy.crossed);
    const lead = lv.styleNote ? lv.styleNote
      : !crossed ? `Buy above ₹${paPx(lv.pivot)}`
      : (buy.kind === "re-arm" ? `Re-arms above ₹${paPx(buy.level)} (trigger ₹${paPx(lv.pivot)} crossed today)`
        : `No entry tonight — trigger ₹${paPx(lv.pivot)} crossed and nothing un-crossed sits above the close`);
    /* V1-C (2026-10-07, amateur-comprehension pass): this was a four-part middle-dot
       chain — "Plan: <level> · stop <px> · N shares · possible loss <rs> if stop hits ·
       ...". It also became a half-migrated line after today.js's plan sentence changed:
       the style note arrived as full sentences and the rest of the chain stayed as
       dots, so the drawer read "... (Plan style E3.) · stop ₹713 · 51 shares".
       Same facts, same order, same numbers, now all sentences. */
    out.text = `Plan: ${lead} Stop ₹${paPx(lv.stop)}. ${lv.shares} shares. Possible loss ₹${paRupees(lv.riskRupees)} if the stop hits. ${window.planSizingInputsLine(lv)}${tail ? ` ${tail}` : ""}`;
    out.numbers = { entry: crossed ? (buy.kind === "re-arm" ? buy.level : null) : lv.pivot, trigger: lv.pivot, stop: lv.stop, shares: lv.shares, riskRupees: lv.riskRupees, target, rr: (tState.state === "live" ? tState.rr : null), crossed };
    out.kind = crossed ? (buy.kind === "re-arm" ? "ready-rearm" : "ready-crossed") : "ready";
    return out;
  }
  if (bucket === "almost") {
    const past = (lv.pastAdr !== null && lv.pastAdr !== undefined && isFinite(lv.pastAdr)) ? Number(lv.pastAdr) : null;
    // F1: a 'below' row says how far the price still has to rise. Never "Buy above".
    if (lv.entryState === "below") {
      const pct = (lv.distPct !== null && isFinite(lv.distPct)) ? Math.abs(lv.distPct).toFixed(1) : "—";
      const pxTxt = (typeof lv.pivot === "number" && isFinite(lv.pivot)) ? lv.pivot.toFixed(2) : "—";
      out.text = `Needs +${pct}% to ₹${pxTxt}`;
      out.kind = "almost-below";
      out.numbers = { entry: lv.pivot, distPct: lv.distPct, pastAdr: past };
      return out;
    }
    if (lv.entryState === "wait" || (past !== null && past > 0 && lv.entryState !== "at")) {
      // P3-85: the re-arm level comes from the ONE reader — never the pivot,
      // which is behind the market on every row in this branch.
      const buy = (typeof window.planBuyLevel === "function") ? window.planBuyLevel(r, lv) : null;
      const rearmTxt = (buy && buy.kind === "re-arm") ? `re-arms above ₹${paPx(buy.level)}`
        : "nothing un-crossed sits above the close — wait for a new base";
      out.text = `Ran ${past === null ? "—" : past.toFixed(1)} ADR past trigger — wait for a pullback · ${rearmTxt}`;
      out.kind = "almost-extended";
    } else {
      out.text = `Needs +${(lv.distPct !== null && isFinite(lv.distPct)) ? Math.abs(lv.distPct).toFixed(1) : "—"}% to ₹${paPx(lv.pivot)}`;
      out.kind = "almost-below";
    }
    out.numbers = { entry: lv.pivot, distPct: lv.distPct, pastAdr: past };
    return out;
  }
  // NOT TRADEABLE (when shown): the refusal in words.
  const adtv = (typeof r.adtvCr === "number" && isFinite(r.adtvCr)) ? r.adtvCr : null;
  if (lv.refuseReason && lv.binding === "liquidity" && adtv !== null) {
    out.text = w
    ? `₹${adtv}Cr traded a day — ${lv.sharesLiq === null ? "the traded-volume cap cannot fill an order" : `the traded-volume cap allows only ${lv.sharesLiq} shares`}`
      : `₹${adtv}Cr traded a day — the ${lv.liqCapPct}% cap allows ${lv.sharesLiq === null ? "—" : lv.sharesLiq} shares`;
    out.kind = "hidden-thin";
  } else {
    out.text = (w ? wordify(lv.refuseReason) : lv.refuseReason) || "not tradeable tonight";
    out.kind = "hidden-other";
  }
  out.numbers = { entry: lv.pivot, stop: lv.stop, shares: lv.shares, riskRupees: lv.riskRupees, target: lv.target };
  return out;
}

// ── A10 · the portfolio heat — ONE function (R5) ────────────────────────────
// READY rows in bucket order, up to maxPositions (6 standard / 4 aggressive);
// heatPct = Σ riskRupees / capital × 100. `k` = the most trades that still fit
// under the cap in list order (the `take the top K only` sentence). Capital unset
// → capitalSet:false and no bar (the caller prints the dash sentence).
function portfolioHeat(rows, settings) {
  const s = settings || {};
  const capital = (typeof s.capital === "number" && isFinite(s.capital) && s.capital > 0) ? s.capital : null;
  const profile = (s.riskProfile === "aggressive") ? "aggressive" : "standard";
  const maxPositions = (profile === "aggressive") ? 4 : 6;
  const maxOpenRisk = (profile === "aggressive") ? 12 : 8;
  const list = (Array.isArray(rows) ? rows : []).slice(0, maxPositions);
  const segments = list.map((x) => {
    const r = x && x.row ? x.row : x;                       // {row, lv} or a bare row
    // a bare row is sized here, through the ONE plan engine — the caller may pass
    // either shape and the heat can never disagree with the plan on the row.
    // S-47 / DEC-069: an absent or invalid setting is passed through as null so
    // the plan engine REFUSES it by name — this branch must never restore the
    // 2% / 25% defaults for a caller whose settings are missing or invalid.
    const lv = (x && x.lv) ? x.lv
      : (r && typeof computeLevels === "function"
        ? computeLevels(r, { capital: capital, riskPct: (typeof s.riskPct === "number" && isFinite(s.riskPct) ? s.riskPct : null), maxExpPct: (typeof s.maxExpPct === "number" && isFinite(s.maxExpPct) ? s.maxExpPct : null), riskProfile: profile })
        : null);
    const risk = lv ? lv.riskRupees : null;
    const grade = (r && r.grade) ? ((typeof r.grade === "string") ? r.grade : r.grade.letter) : null;
    return {
      sym: r ? r.s : null,
      riskRupees: (typeof risk === "number" && isFinite(risk)) ? risk : 0,
      grade: grade || null,
      pct: (capital !== null) ? ((typeof risk === "number" && isFinite(risk) ? risk : 0) / capital) * 100 : null,
    };
  });
  const totalRisk = segments.reduce((a, seg) => a + seg.riskRupees, 0);
  const heatPct = (capital !== null) ? (totalRisk / capital) * 100 : null;
  let acc = 0, k = 0;
  for (const seg of segments) {
    const p = (seg.pct === null) ? 0 : seg.pct;
    if (acc + p <= maxOpenRisk + 1e-9) { acc += p; k += 1; } else break;
  }
  return {
    capitalSet: capital !== null,
    capital: capital,
    profile: profile,
    maxPositions: maxPositions,
    maxOpenRisk: maxOpenRisk,
    n: segments.length,
    segments: segments,
    totalRisk: totalRisk,
    heatPct: heatPct,
    over: (heatPct !== null) && (heatPct > maxOpenRisk),
    k: k,
  };
}
// The one-line sentence the bar prints (`Take all 4: 9.1% of your account at risk
// (cap 12%)`, or the dash sentence when capital is unset).
function portfolioHeatText(heat) {
  const h = heat || {};
  if (!h.capitalSet) return "— set your account size in Settings & Gates";
  const pct = (h.heatPct === null) ? "—" : h.heatPct.toFixed(1);
  return `Take all ${h.n}: ${pct}% of your account at risk (cap ${h.maxOpenRisk}%)`;
}

// The FZ card's chart host keeps the app's mini-chart painter (mountMiniCandles),
// so the size floor above applies to it unchanged — this helper is the probe's
// read of that host (the FZ card's own `.fz-chart` box + the mode painted in it).
function fzChartModeOf(scope) {
  try {
    const cv = scope && scope.querySelector ? scope.querySelector("canvas.rc-candles-cv") : null;
    return cv ? (cv.getAttribute("data-mode") || null) : null;
  } catch (_) { return null; }
}

if (typeof window !== "undefined") {
  window.SatMapsPartA = {
    tags: PA_TAGS, tagFor: paTagFor, familyTags: paFamilyTags, planFamily: paPlanFamily,
    tagsHtml: paTagsHtml, tagHtml: paTagHtml,
    outcomeKey: PA_FAMILY_OUTCOME_KEY, outcomeFor: paOutcomeFor, edgeChip: paEdgeChip, edgeChipHtml: paEdgeChipHtml,
    chipWhy: PA_CHIP_WHY,
    sentence: paSentence, px: paPx, rupees: paRupees,
    portfolioHeat: portfolioHeat, portfolioHeatText: portfolioHeatText,
    chartModeOf: fzChartModeOf,
    minCandlePaneH: MIN_CANDLE_PANE_H, minCandleBarW: MIN_CANDLE_BAR_W, minLineAnnotations: MIN_LINE_ANNOTATIONS,
    miniChartMode: miniChartMode,
  };
}

