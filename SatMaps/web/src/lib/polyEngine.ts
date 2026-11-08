/* PE_UI (design/POLYMORPHIC_ENGINE_INTEGRATION_PLAN_2026-11-01.md): pure readers for the polymorphic-engine outputs.
   Producers are not changed here. Every reader returns null (or an empty list) when its input is missing, so each screen shows a calm
   "not built yet" state instead of an invented value. Teacher setups are EXPERIMENTAL and attention only (teachers.json status). */

export const TEACHER_TOKENS = ["MANAS", "UMANG", "SAKATA", "CHHIRAG", "DALTON"] as const;
export const EXPERIMENTAL_WORD = "EXPERIMENTAL";

type Obj = Record<string, unknown>;
const isObj = (x: unknown): x is Obj => !!x && typeof x === "object" && !Array.isArray(x);
/** Walks a path of keys; any missing link yields undefined. */
export function at(o: unknown, ...path: string[]): unknown {
  let cur: unknown = o;
  for (const k of path) { if (!isObj(cur)) return undefined; cur = cur[k]; }
  return cur;
}
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const bool = (v: unknown): boolean | null => (typeof v === "boolean" ? v : null);
const str = (v: unknown): string | null => (typeof v === "string" && v.length > 0 ? v : null);
/** market_state.json wraps each reading as {value, label}. */
const mv = (o: unknown, path: string): unknown => at(o, ...path.split("."), "value");
const mlabel = (o: unknown, path: string): string | null => str(at(o, ...path.split("."), "label"));

/* ---------------------------------------------------------------- market state */

import { PHASE_WORDS } from "./plain";
export { PHASE_WORDS } from "./plain";

export interface MarketLine { state: string; phase: string; text: string; off: number; on: number }

/** The one plain line for the TONIGHT top band. Null when market_state.json is missing.
 *  A setup is ON when teachers.json marks intended_today; OFF when its intended_states do not include the router state. */
export function marketLine(ms: unknown, t: unknown): MarketLine | null {
  const state = str(mv(ms, "router.state"));
  if (!state) return null;
  const phase = str(mv(ms, "phase")) ?? "";
  const phaseWord = PHASE_WORDS[phase] ?? (phase ? phase.toLowerCase().replace(/_/g, " ") : "phase not read");
  const setups = Array.isArray(at(t, "setups")) ? (at(t, "setups") as Obj[]) : null;
  let off = 0, on = 0;
  const needs = new Set<string>();
  if (setups) for (const s of setups) {
    const states = Array.isArray(s.intended_states) ? (s.intended_states as unknown[]).filter((x): x is string => typeof x === "string") : null;
    if (s.intended_today === true) on += 1;
    else if (states && states.length && !states.includes(state)) { off += 1; needs.add(states.join(" or ")); }
  }
  const setupPart = setups
    ? `${off} setups off (they need ${[...needs].join(", ") || "another state"}), ${on} allowed now`
    : "setup switches not built yet";
  return {
    state, phase, off, on,
    text: `Market: ${state} · ${phaseWord}. ${setupPart}. Teacher setups are ${EXPERIMENTAL_WORD}, attention only.`,
  };
}

export interface StateCell { k: string; label: string; value: string; tip: string; pct: number | null; /** optional reference tick on the bar, 0-100 */ mark?: number | null }

/** The state vector, one cell per reading. pct (0-100) drives the bar in every cell; null = "not read" (empty bar). mark = a reference tick (0-100). */
export function stateVector(ms: unknown): StateCell[] {
  if (!isObj(ms)) return [];
  const cells: StateCell[] = [];
  const state = str(mv(ms, "router.state"));
  cells.push({ k: "router", label: "Market state", value: state ?? "not read", tip: mlabel(ms, "router.state") ?? "Router state (EXPANDING or CHOPPY).", pct: state === "EXPANDING" ? 100 : state === "CHOPPY" ? 0 : null, mark: 50 });
  const phase = str(mv(ms, "phase"));
  const days = num(mv(ms, "days_since_flush"));
  cells.push({ k: "phase", label: "Phase", value: `${PHASE_WORDS[phase ?? ""] ?? (phase ?? "not read")}${days != null ? ` · ${days} sessions since flush` : ""}`, tip: `${mlabel(ms, "phase") ?? "Phase of the market cycle."} Bar = sessions since the last flush on a 10-session scale.`, pct: days != null ? Math.min(100, days * 10) : null });
  const vix = num(mv(ms, "vix.close")), vixP = num(mv(ms, "vix.pctile_1y"));
  cells.push({ k: "vix", label: "India VIX", value: vix != null ? `${vix.toFixed(1)}${vixP != null ? ` · ${Math.round(vixP)}th pct of year` : ""}` : "not read", tip: `${mlabel(ms, "vix.close") ?? "India VIX close"}. ${str(mv(ms, "vix.gate_label")) ?? ""}`.trim(), pct: vixP });
  for (const [k, label] of [["breadth.pct_above_20d", "Above 20-day avg"], ["breadth.pct_above_50d", "Above 50-day avg"], ["breadth.pct_above_200d", "Above 200-day avg"]] as const) {
    const v = num(mv(ms, k));
    cells.push({ k, label, value: v != null ? `${v.toFixed(1)}%` : "not read", tip: mlabel(ms, k) ?? label, pct: v });
  }
  const sd = num(mv(ms, "breadth.dispersion_sd_pct")), sdP = num(mv(ms, "breadth.dispersion_pctile_1y"));
  cells.push({ k: "dispersion", label: "Stock spread today", value: sd != null ? `${sd.toFixed(2)}% sd${sdP != null ? ` · ${Math.round(sdP)}th pct` : ""}` : "not read", tip: `${mlabel(ms, "breadth.dispersion_sd_pct") ?? "spread of stock moves today"}. ${mlabel(ms, "breadth.dispersion_pctile_1y") ?? ""}`.trim(), pct: sdP });
  const corr = num(mv(ms, "correlation.mean_pairwise_20d"));
  cells.push({ k: "corr", label: "Stocks moving together (20d)", value: corr != null ? corr.toFixed(2) : "not read", tip: mlabel(ms, "correlation.mean_pairwise_20d") ?? "Average correlation of the largest liquid stocks.", pct: corr != null ? Math.round(corr * 100) : null });
  const thrust = bool(mv(ms, "breadth.breadth_thrust")), wash = bool(mv(ms, "breadth.washout"));
  cells.push({ k: "thrust", label: "Thrust / washout", value: thrust == null || wash == null ? "not read" : `${thrust ? "thrust" : "no thrust"} · ${wash ? "washout" : "no washout"}`, tip: `${mlabel(ms, "breadth.breadth_thrust") ?? "breadth thrust"} · ${mlabel(ms, "breadth.washout") ?? "washout"} (PROVISIONAL rules). Bar full = thrust on.`, pct: thrust == null ? null : thrust ? 100 : 0 });
  const fii = num(mv(ms, "fii_dii.fii_net_cr"));
  cells.push({ k: "fii", label: "FII cash net · today only, 1 session", value: fii != null ? `₹${Math.round(fii).toLocaleString("en-IN")} cr` : "not read", tip: `${mlabel(ms, "fii_dii.fii_net_cr") ?? "FII cash net, INR crore."} Single-session reading; the flow panel separately reports historical coverage. Bar right of the tick = net bought, left = net sold.`, pct: fii == null ? null : fii > 0 ? 75 : 25, mark: 50 });
  const h = num(mv(ms, "trend_tests.hurst_H"));
  cells.push({ k: "hurst", label: "Trend persistence", value: h != null ? h.toFixed(2) : "not read", tip: `Hurst exponent (secondary). ${mlabel(ms, "trend_tests.hurst_H") ?? ""} Tick = 0.50 (random walk). Never a gate here.`, pct: h != null ? Math.max(0, Math.min(100, h * 100)) : null, mark: 50 });
  return cells;
}

export interface StateTableRow { k: string; label: string; value: string }

/** Every reading in market_state.json for the LAB table: nested {value,label} leaves are flattened so no field is dropped. */
export function stateTable(ms: unknown): StateTableRow[] {
  if (!isObj(ms)) return [];
  const rows: StateTableRow[] = [];
  const walk = (o: unknown, prefix: string) => {
    if (!isObj(o)) return;
    if ("value" in o && !isObj(o.value)) {
      const v = o.value;
      const shown = v === null || v === undefined ? "none" : typeof v === "boolean" ? (v ? "yes" : "no") : typeof v === "number" ? String(Math.round(v * 1000) / 1000) : String(v);
      rows.push({ k: prefix, label: str(o.label) ?? prefix, value: shown });
      return;
    }
    for (const [k, v] of Object.entries(o)) if (k !== "schema") walk(v, prefix ? `${prefix}.${k}` : k);
  };
  walk(ms, "");
  return rows.filter((r) => !r.k.startsWith("sources") && !r.k.startsWith("notes") && !r.k.startsWith("built_at"));
}

/* ---------------------------------------------------------------- teacher setups */

/** Plain words for a setup id: the teacher token is dropped and the rest read as words. MANAS_BOTTOM_REVERSAL -> "bottom reversal". */
export function teacherSetupWords(setupId: string): string {
  const plain: Record<string, string> = {
    UMANG_DEP_ARCH: "Delayed repricing breakout",
    SAKATA_UR_ARCH: "Undercut and reclaim",
    CHHIRAG_WIB_MOTHER_CHILD: "Tight pause inside a base",
    CHHIRAG_DEEP_BASE_LOW_CHEAT: "Lower third of deep base",
    CHHIRAG_IPO_BREAKOUT_TAG: "New listing base breakout",
    CHHIRAG_IPO_SETUP_TAG: "New listing near base top",
    CHHIRAG_IPO_ARCH: "IPO base entry",
  };
  if (plain[setupId]) return plain[setupId]!;
  const parts = setupId.split("_").filter((p, i) => !(i === 0 && (TEACHER_TOKENS as readonly string[]).includes(p)));
  /* short tokens are acronyms (UR, IPO, MA, EP) and stay upper case; longer words read in lower case */
  const words = (parts.length ? parts : setupId.split("_")).map((p) => (p.length <= 3 ? p.toUpperCase() : p.toLowerCase())).join(" ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export interface TeacherChip { key: string; short: string; words: string; label: string; mechanism: string; provisional: boolean; intendedToday: boolean }

/** Up to `max` teacher setups that fired on this stock (teachers.json stocks[sym].fired, vetoed rows excluded). [] when none or no file. */
export function teacherChipsFor(t: unknown, sym: string, max = 2): TeacherChip[] {
  const fired = at(t, "stocks", sym, "fired");
  if (!Array.isArray(fired)) return [];
  const setups = (Array.isArray(at(t, "setups")) ? at(t, "setups") : []) as Obj[];
  const out: TeacherChip[] = [];
  for (const f of fired as Obj[]) {
    if (out.length >= max) break;
    const id = str(f.setup_id);
    if (!id) continue;
    const short = (str(f.teacher) ?? "SETUP").split("_")[0] || "SETUP";
    const words = teacherSetupWords(id);
    const reg = setups.find((s) => s.setup_id === id);
    out.push({
      key: id, short, words, label: `${short} · ${words}`,
      mechanism: str(f.mechanism) ?? str(reg?.mechanism) ?? "mechanism not recorded",
      provisional: f.provisional === true || reg?.provisional === true,
      intendedToday: reg?.intended_today === true,
    });
  }
  return out;
}

export interface TeacherSetupRow { setup: string; teacher: string; provisional: boolean; intendedToday: boolean; mechanism: string; gate: string }

/** The registry of teacher setups (teachers.json setups[]) for the LAB list. [] when the file is missing. */
export function teacherSetupRows(t: unknown): TeacherSetupRow[] {
  const setups = at(t, "setups");
  if (!Array.isArray(setups)) return [];
  return (setups as Obj[]).filter((s) => str(s.setup_id)).map((s) => ({
    setup: str(s.setup_id)!, teacher: str(s.teacher) ?? "", provisional: s.provisional === true, intendedToday: s.intended_today === true,
    mechanism: str(s.mechanism) ?? "", gate: Array.isArray(s.intended_states) ? (s.intended_states as unknown[]).join(" or ") : "",
  }));
}

/* ---------------------------------------------------------------- stage (structure.json) */

export interface StageInfo { headline: string; base: number | null; veto: boolean; ignition: string | null; touch: number | null; tip: string }

/** Stage chip for one stock: "Stage 2 · base 2". Null when the stock has no stage detector output (structure.json stocks[sym].fired.stage_*). */
export function stageFor(structure: unknown, sym: string): StageInfo | null {
  const fired = at(structure, "stocks", sym, "fired");
  if (!isObj(fired)) return null;
  const s2 = isObj(fired.stage_stage2) ? fired.stage_stage2 : null;
  const base = isObj(fired.stage_base) ? fired.stage_base : null;
  const touch = isObj(fired.stage_ma50_touch) ? fired.stage_ma50_touch : null;
  if (!s2 && !base) return null;
  if (s2 && s2.aligned === false) return null;
  const baseNo = num(base?.baseNo) ?? num(s2?.baseNo);
  const veto = base?.veto === true || s2?.veto === true;
  const ignition = str(s2?.ignitionDate);
  const touchNo = num(touch?.touchNo);
  const headline = `Stage 2${baseNo != null ? ` · base ${baseNo}` : ""}${veto ? " · breakouts vetoed" : baseNo != null && baseNo >= 4 ? " · late base" : ""}`;
  const defs = at(structure, "defs");
  const defText = isObj(defs) ? (str(defs.stage_stage2) ?? "") : "";
  const weight = num(base?.weight) ?? num(s2?.weight);
  const facts = [ignition ? `ignited ${ignition}` : null, baseNo != null ? `base ${baseNo}${weight != null ? ` (weight ${weight})` : ""}` : null, touchNo != null ? `MA50 touch ${touchNo}` : null].filter(Boolean).join(" · ");
  return { headline, base: baseNo, veto, ignition, touch: touchNo, tip: `${facts}. ${baseNo != null && baseNo >= 4 ? "Late base lowers grade; this reading alone is not a hard veto. " : ""}${defText}`.trim() };
}

/* ---------------------------------------------------------------- IPO base class (ipo.json) */

export const IPO_CLASS_LABEL: Record<string, string> = {
  J_CURVE: "J-curve", IPO_FLAG: "IPO flag", SHALLOW_NARROW: "Shallow narrow", SHALLOW_WIDE: "Shallow wide",
  DEEP_NARROW: "Deep narrow", DEEP_WIDE: "Deep wide", BOTTOM_CARVING: "Long repair base",
};

export interface IpoClassInfo { label: string; rule: string }

/** The class chip and its rule. The numbers come from ipo.json classRules, not from this code. */
export function ipoClassFor(baseClass: unknown, classRules: unknown): IpoClassInfo | null {
  const cls = str(baseClass);
  if (!cls) return null;
  const label = IPO_CLASS_LABEL[cls] ?? cls.toLowerCase().replace(/_/g, " ");
  const r = (k: string) => num(at(classRules, k));
  const dShallow = r("shallowMaxDepth"), dDeep = r("deepMaxDepth"), sN = r("shallowNarrowMaxD"), dN = r("deepNarrowMaxD");
  const rules: Record<string, string> = {
    J_CURVE: "J-curve: a young base with a right-side tight close",
    IPO_FLAG: "IPO flag: a short flag near the listing high",
    SHALLOW_NARROW: `Shallow narrow: depth up to ${dShallow ?? "?"}%, base up to ${sN ?? "?"} sessions old`,
    SHALLOW_WIDE: `Shallow wide: depth up to ${dShallow ?? "?"}%, base older than ${sN ?? "?"} sessions`,
    DEEP_NARROW: `Deep narrow: depth ${dShallow ?? "?"} to ${dDeep ?? "?"}%, base up to ${dN ?? "?"} sessions old`,
    DEEP_WIDE: `Deep wide: depth ${dShallow ?? "?"} to ${dDeep ?? "?"}%, base older than ${dN ?? "?"} sessions`,
    BOTTOM_CARVING: `Long repair base: depth over ${dDeep ?? "?"}%; a breakout needs a right-side pocket first`,
  };
  return { label, rule: rules[cls] ?? `${label} (rule text not in this build)` };
}

/* ---------------------------------------------------------------- survival-layer sizing (setups.json cards[].size) */

/** Plain words for the binding token build_setups / pe_survival writes into size.binding. */
export const BIND_WORDS: Record<string, string> = {
  risk: "risk budget", adtv: "liquidity cap (ADV)", cash: "account cash", heat: "portfolio heat", sleeve: "experiment sleeve",
  status: "status not READY", capacity: "traded value floor", regime: "regime", brake: "live brake", evidence: "evidence maturity",
  turnover: "turnover gate", theme: "theme cap", earnings: "pre-earnings trim", circuit: "circuit lock", cascade: "cascade veto",
};

export interface SizeNote { text: string; bound: string; rules: string[]; hasRules: boolean; risk: number | null; shares: number | null }

/** The sizing line for one card. Null when the card has no size object. A setups.json without bindingRules is reported, not hidden. */
export function sizeNoteFor(size: unknown): SizeNote | null {
  if (!isObj(size)) return null;
  const shares = num(size.shares);
  const token = str(size.binding);
  const bound = token ? (BIND_WORDS[token] ?? token) : "not read";
  const rules = Array.isArray(size.bindingRules) ? (size.bindingRules as unknown[]).filter((x): x is string => typeof x === "string") : [];
  const risk = num(size.loss);
  const text = shares != null && shares > 0
    ? `₹${Math.round(risk ?? 0).toLocaleString("en-IN")} risk · bound by: ${bound}`
    : `not sized · bound by: ${bound}`;
  return { text, bound, rules, hasRules: rules.length > 0, risk, shares };
}

/* ---------------------------------------------------------------- Kalman (kalman.json) */

export interface KalmanHint { trendPct: number; z: number | null; trail: number | null; text: string }

/** Velocity and residual for one stock. Null when the symbol is not in kalman.json. */
export function kalmanFor(k: unknown, sym: string): KalmanHint | null {
  const syms = at(k, "symbols");
  const cols = at(k, "cols");
  if (!Array.isArray(syms) || !isObj(cols)) return null;
  const i = (syms as unknown[]).indexOf(sym);
  if (i < 0) return null;
  const T = num((cols.T as unknown[] | undefined)?.[i]);
  if (T == null) return null;
  const z = num((cols.z as unknown[] | undefined)?.[i]);
  const trail = num((cols.trail as unknown[] | undefined)?.[i]);
  const trendPct = (Math.exp(T) - 1) * 100;
  return {
    trendPct, z, trail,
    text: `trend ${trendPct >= 0 ? "+" : ""}${trendPct.toFixed(2)}% a session${z != null ? ` · residual z ${z.toFixed(2)}` : ""}${trail != null ? ` · trail ₹${Math.round(trail).toLocaleString("en-IN")}` : ""}`,
  };
}

/* ---------------------------------------------------------------- teacher lanes (decisions.json) */

export interface TeacherLaneRow { lane: string; subject: string; setup: string; maturity: string; lifecycle: string; rank: number | null }

/** Decision rows from the teacher builder (source "teachers"). Shown as EXPERIMENTAL; this build never marks them actionable. */
export function teacherLaneRows(decisions: unknown): TeacherLaneRow[] {
  const rows = at(decisions, "rows");
  if (!Array.isArray(rows)) return [];
  return (rows as Obj[])
    .filter((r) => r.source === "teachers" && str(r.lane))
    .map((r) => ({
      lane: str(r.lane)!, subject: str(r.subject) ?? "", setup: str(r.variant) ?? str(r.lane)!.split(":").pop() ?? "",
      maturity: str(r.maturity) ?? EXPERIMENTAL_WORD, lifecycle: str(r.lifecycle_state) ?? "", rank: num(r.attention_rank),
    }))
    .sort((a, b) => (a.rank ?? 1e9) - (b.rank ?? 1e9));
}

/* ---------------------------------------------------------------- interlink models (design/PE_UI_INTERLINK_SPEC_2026-11-01.md) */

export const SWITCH_TEACHERS = ["MANAS", "UMANG", "SAKATA", "CHHIRAG"] as const;

export interface SwitchCell { setupId: string; words: string; on: boolean; fired: number; shadow: number | null; provisional: boolean; members: string[]; states: string[]; gate: string; mechanism: string; evidence: string[] }
export interface SwitchModel { state: string | null; columns: { teacher: string; cells: SwitchCell[]; fired: number; on: number }[]; shared: SwitchCell[]; maxFired: number }

/** The teacher x setup grid: ON = intended in today's state, OFF = not, shadow = what it would fire under EXPANDING. Null without teachers.json. */
export function switchboardModel(t: unknown, ms?: unknown): SwitchModel | null {
  const setups = at(t, "setups");
  if (!Array.isArray(setups)) return null;
  const members = new Map<string, string[]>();
  const stocks = at(t, "stocks");
  if (isObj(stocks)) for (const [sym, v] of Object.entries(stocks)) {
    const fired = isObj(v) && Array.isArray(v.fired) ? (v.fired as Obj[]) : [];
    for (const f of fired) { const id = str(f.setup_id); if (id) members.set(id, [...(members.get(id) ?? []), sym]); }
  }
  const shadow = isObj(at(t, "shadow_would_fire")) ? (at(t, "shadow_would_fire") as Obj) : {};
  const cellOf = (s: Obj): SwitchCell => {
    const id = str(s.setup_id) ?? "";
    const mem = members.get(id) ?? [];
    const states = Array.isArray(s.intended_states) ? (s.intended_states as unknown[]).filter((x): x is string => typeof x === "string") : [];
    return {
      setupId: id, words: teacherSetupWords(id), on: s.intended_today === true, fired: mem.length, shadow: num(shadow[id]),
      provisional: s.provisional === true, members: mem, states, gate: states.join(" or ") || "not stated",
      mechanism: str(s.mechanism) ?? "mechanism not recorded", evidence: Array.isArray(s.evidence) ? (s.evidence as unknown[]).filter((x): x is string => typeof x === "string") : [],
    };
  };
  const cells = (setups as Obj[]).filter((s) => str(s.setup_id)).map((s) => ({ teacher: (str(s.teacher) ?? "").split("_")[0] ?? "", cell: cellOf(s) }));
  const columns = SWITCH_TEACHERS.map((tc) => {
    const cs = cells.filter((x) => x.teacher === tc).map((x) => x.cell);
    return { teacher: tc, cells: cs, fired: cs.reduce((a, c) => a + c.fired, 0), on: cs.filter((c) => c.on).length };
  });
  const shared = cells.filter((x) => !(SWITCH_TEACHERS as readonly string[]).includes(x.teacher)).map((x) => x.cell);
  const all = [...columns.flatMap((c) => c.cells), ...shared];
  return { state: str(mv(ms, "router.state")), columns, shared, maxFired: Math.max(1, ...all.map((c) => c.fired)) };
}

export interface EngineTest { label: string; pass: boolean | null; word: string }
export interface EngineState { head: string; sub: string; tests: EngineTest[]; off: number; on: number }

/** The one state line (TOP BAND, MARKET hero): state, phase, day after flush, the router tests as ticks, setups off / on. Null without market_state.json. */
export function engineStateModel(ms: unknown, t: unknown): EngineState | null {
  const state = str(mv(ms, "router.state"));
  if (!state) return null;
  const phase = str(mv(ms, "phase")) ?? "";
  const days = num(mv(ms, "days_since_flush"));
  const phaseWord = PHASE_WORDS[phase] ?? (phase ? phase.toLowerCase().replace(/_/g, " ") : "phase not read");
  const sm = switchboardModel(t, ms);
  const all = sm ? [...sm.columns.flatMap((c) => c.cells), ...sm.shared] : [];
  const on = all.filter((c) => c.on).length, off = all.length - on;
  /* OFF does not always mean "needs another router state": read each setup's stated states and name the ones it still needs.
     The old line hard-coded "need EXPANDING", which contradicted the EXPANDING headline (UX-P0, 2026-11-05). */
  const offCells = all.filter((c) => !c.on);
  const needs = new Set<string>();
  let unstated = 0, otherReason = 0;
  for (const c of offCells) {
    if (!c.states.length) unstated += 1;
    else if (c.states.includes(state)) otherReason += 1;
    else c.states.forEach((s) => needs.add(s));
  }
  const needBits: string[] = [];
  if (needs.size) needBits.push(`need ${[...needs].join(" or ")}`);
  if (unstated) needBits.push(`${unstated} no state stated`);
  if (otherReason) needBits.push(`${otherReason} off for another reason`);
  const tri = (v: unknown): boolean | null => (typeof v === "boolean" ? v : null);
  const sma = tri(at(ms, "router", "trend_200sma", "value"));
  const cyc = str(at(ms, "router", "cycle_21ema_r81", "value"));
  const stress = str(at(ms, "router", "stress_test_r83", "value"));
  const reclaim = tri(at(ms, "router", "post_flush_reclaim", "value"));
  const word = (p: boolean | null) => (p === true ? "pass" : p === false ? "fail" : "not running");
  const tests: EngineTest[] = [
    { label: "Index above its 200-session average", pass: sma, word: word(sma) },
    { label: "21-session cycle (R81) on", pass: cyc == null ? null : cyc === "ON", word: cyc == null ? "not read" : cyc === "ON" ? "on" : "off" },
    { label: "Stress test (R83) passed", pass: stress == null || stress === "NONE" ? null : stress === "PASS", word: stress == null || stress === "NONE" ? "not running" : stress },
    { label: "Post-flush reclaim bridge", pass: reclaim, word: word(reclaim) },
  ];
  return {
    head: `${state} · ${phaseWord}${days != null ? ` · day ${days} after flush` : ""}`,
    sub: sm ? `${off} setups off (${needBits.join("; ") || "no state match"}) · ${on} on today` : "setup switches not built yet",
    tests, off, on,
  };
}

/** Plain policy label for teachers.json exit_policy, e.g. CHHIRAG_IPO_TRAIL -> "CHHIRAG IPO trail". Null when the setup has no policy. */
export function exitPlanFor(t: unknown, setupId: string, state: string | null): { line: string; policy: string; horizon: number | null } | null {
  const reg = (Array.isArray(at(t, "setups")) ? (at(t, "setups") as Obj[]) : []).find((s) => s.setup_id === setupId);
  const policy = str(reg?.exit_policy);
  if (!policy) return null;
  const horizon = num(reg?.horizon);
  const words = policy.split("_").map((p) => (p.length <= 3 ? p.toUpperCase() : p.toLowerCase())).join(" ").replace(/^./, (c) => c.toUpperCase());
  return { line: `Exit${state ? ` (${state})` : ""}: ${words}${horizon != null ? ` · horizon ${horizon} sessions` : ""} · ${EXPERIMENTAL_WORD}`, policy, horizon };
}

/* ---------------------------------------------------------------- ?eng= filter members (SETUPS, COMMAND, RADAR, FLOW) */

/** Symbols that fired teacher setup `eng` (teachers.json stocks[sym].fired). Null when there is no filter or no teachers.json (the list then shows everything and says so). */
export function engSymbols(t: unknown, eng: string | null): Set<string> | null {
  const stocks = at(t, "stocks");
  if (!eng || !isObj(stocks)) return null;
  const out = new Set<string>();
  for (const [sym, v] of Object.entries(stocks)) {
    const fired = isObj(v) && Array.isArray(v.fired) ? (v.fired as Obj[]) : [];
    if (fired.some((f) => f.setup_id === eng)) out.add(sym);
  }
  return out;
}

/** The removable pill text: "Showing: MANAS Bottom reversal (3 stocks)". */
export function engPillText(t: unknown, eng: string | null): string | null {
  if (!eng) return null;
  const n = engSymbols(t, eng)?.size;
  return `${teacherSetupWords(eng)}${n != null ? ` (${n} ${n === 1 ? "stock" : "stocks"})` : " (teachers.json not built yet: list not filtered)"}`;
}

/** The hash panel parameter, e.g. "#market?panel=state" -> "state". Null when absent. */
export function panelFromHash(hash: string): string | null {
  return new URLSearchParams(hash.replace(/^#/, "").split("?")[1] ?? "").get("panel");
}

/* ---------------------------------------------------------------- exit wording (exit_versions.json, written by archetypes.py --export-exit-versions) */

export const EXIT_PARTIAL_WORDS: Record<string, string> = { R1_OR_SUPPLY: "sell 1/3 at +1R or first supply", R1_OR_5PCT: "sell 1/3 at +1R or +5%, whichever first", R2: "sell 1/3 at +2R" };
export const EXIT_TRAIL_WORDS: Record<string, string> = { EMA10: "10-day average closes", EMA21: "21-day average closes", SMA50: "50-day average closes", KALMAN: "Kalman trail", SELECT: "the average this stock has held most" };
export const EXIT_CLOSE_WORDS: Record<string, string> = { ONE: "one close", R55: "two closes in a row", R81: "a second close below the prior low" };
export const EXIT_VERSION_DEFAULT = "poly_default";
export const EXIT_LEGACY = "legacy_be1r";

/** One state's rule set in plain words. A missing leg says so. */
export function exitLegWords(leg: unknown, closeRule: unknown): string {
  if (!isObj(leg)) return "not in exit_versions.json";
  const partial = str(leg.partial);
  const be = leg.be;
  const beWords = be === "AFTER_PARTIAL" ? "stop to entry after the partial" : typeof be === "number" ? `original stop until +${be}R` : "original stop holds";
  const trail = str(leg.trail);
  const trims = Array.isArray(leg.trims) && leg.trims.length ? "extension trims" : null;
  const close = str(closeRule);
  return [
    partial ? (EXIT_PARTIAL_WORDS[partial] ?? partial) : "no partial sale",
    beWords,
    `trail ${trail ? (EXIT_TRAIL_WORDS[trail] ?? trail) : "not stated"}`,
    trims,
    close ? `exit on ${EXIT_CLOSE_WORDS[close] ?? close}` : null,
  ].filter(Boolean).join(" · ");
}

export interface ExitPlanModel { line: string; hover: string; version: string; state: string | null }

/** ExitPlanLine model: today's branch (router state) in plain words; the other branch and the legacy rule go in the hover. Null when exit_versions.json is missing or lacks the version. */
export function exitPlanModel(vx: unknown, state: string | null, vid: string = EXIT_VERSION_DEFAULT): ExitPlanModel | null {
  const v = at(vx, vid);
  if (!isObj(v)) return null;
  const st = state === "CHOPPY" || state === "EXPANDING" ? state : null;
  const other = st === "CHOPPY" ? "EXPANDING" : "CHOPPY";
  const vLabel = str(v.label) ?? vid;
  const legacy = at(vx, EXIT_LEGACY);
  const todayWords = st ? exitLegWords(v[st], v.close_rule) : "router state not read: both branches are in the hover";
  const otherWords = st ? exitLegWords(v[other], v.close_rule) : `CHOPPY: ${exitLegWords(v.CHOPPY, v.close_rule)}; EXPANDING: ${exitLegWords(v.EXPANDING, v.close_rule)}`;
  const legacyWords = st && isObj(legacy) ? exitLegWords(legacy[st], legacy.close_rule) : null;
  return {
    line: `Exit${st ? ` (${st})` : ""}: ${todayWords}`,
    hover: [
      st ? `Other branch (${other}): ${otherWords}.` : `${otherWords}.`,
      legacyWords ? `Legacy rule for ${st} (${EXIT_LEGACY}): ${legacyWords}.` : null,
      `Version ${vid}: ${vLabel}.`,
    ].filter(Boolean).join(" "),
    version: vid, state: st,
  };
}

/** The phase sequence in market_state.py order (FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND), with today's phase marked. Null without market_state.json. */
export const PHASE_ORDER = ["FLUSH", "BOUNCE", "FAILED_RALLY", "ROTATION", "TREND"] as const;
export function phaseSequence(ms: unknown): { items: { key: string; word: string; today: boolean }[]; today: string | null } | null {
  const phase = str(mv(ms, "phase"));
  if (!phase) return null;
  return {
    today: phase,
    items: PHASE_ORDER.map((k) => ({ key: k, word: PHASE_WORDS[k] ?? k.toLowerCase().replace(/_/g, " "), today: k === phase })),
  };
}

/** Sectors (industry names from today_slice rows) that hold at least one of the given symbols. Empty set when members is empty. */
export function sectorsHolding(rows: readonly { s?: string; ind?: string | null }[] | null | undefined, members: readonly string[]): Set<string> {
  const out = new Set<string>();
  if (!rows || !members.length) return out;
  const m = new Set(members);
  for (const r of rows) if (r.s && r.ind && m.has(r.s)) out.add(r.ind);
  return out;
}

/** The router's own plain sentence (market_state router.state.label), used where a screen needs a line about the market. Null without market_state.json. */
export function routerSentence(ms: unknown): string | null {
  const l = mlabel(ms, "router.state");
  return l ? `${l}.` : null;
}

/** The one regime headline every screen uses: "CHOPPY · failed rally · day 4 after flush". Null without market_state.json. */
export function marketHead(ms: unknown): string | null {
  return engineStateModel(ms, null)?.head ?? null;
}
