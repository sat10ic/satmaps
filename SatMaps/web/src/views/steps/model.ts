/* Step screens and picture gallery: every number drawn, read from the payloads as they are on disk (design v3 rev 2).
   Pure functions; tools/ux_overhaul/verify_steps_clean.cjs recomputes each from the same files and compares with the page.
   Files: poly_read.json (engine read), stock_axes.json (market block, per-stock and group readings), cloud_market.json (history),
   cloud_groups.json, cloud_movers.json, findings.json, asym_board.json, the four paper_ledger*.json, positions_copilot.json, data_dates.json. */
import { statusOf, type Held, type StatusRead } from "./status";
import { marketWord, plain } from "./words";
import type { CalDay, Flow, HL, MState, YearDay } from "./pictures/market";
import type { MapGroup, RaceGroup, DotRow, BusyDot, RotGroup } from "./pictures/movers";
import type { Band, CandDot, Ring } from "./pictures/candidates";
import type { Pair, Result } from "./pictures/proof";
import type { Rule, TradeDraw } from "./pictures/plan";

type J = any; // eslint-disable-line @typescript-eslint/no-explicit-any
const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);
const median = (a: number[]) => { const s = [...a].sort((x, y) => x - y); const n = s.length; return n ? (n % 2 ? s[(n - 1) / 2]! : (s[n / 2 - 1]! + s[n / 2]!) / 2) : 0; };

/* ---------------- step 1 ---------------- */
export function calendarDays(cm: J): CalDay[] {
  const h = cm?.history; if (!h?.date) return [];
  return (h.date as string[]).map((d, i) => ({ d, state: h.state?.[i] ?? null, uptrend: num(h.breadth_50d_pct?.[i]) }));
}
/** the Step 1 hero: every session of cloud_market.json's history with its state, uptrend share, new yearly highs and lows, and explosive days */
export function yearDays(cm: J): YearDay[] {
  const h = cm?.history; if (!h?.date) return [];
  return (h.date as string[]).map((d, i) => ({ d, state: h.state?.[i] ?? null, uptrend: num(h.breadth_50d_pct?.[i]), highs: Number(h.new_52w_highs?.[i] ?? 0), lows: Number(h.new_52w_lows?.[i] ?? 0), explosive: Number(h.explosive_days?.[i] ?? 0) }));
}
export const breadthChange = (cm: J) => ({ week: num(cm?.today?.breadth_change_5_sessions_pts), month: num(cm?.today?.breadth_change_20_sessions_pts) });
export const runOf = (cm: J, P: J) => ({ state: String(cm?.today?.run?.state ?? P?.market?.current_run?.state ?? "choppy"), sessions: Number(cm?.today?.run?.sessions ?? P?.market?.current_run?.sessions ?? 0) });
export const trendShares = (cm: J) => ({ short: Number(cm?.today?.above_20d_pct ?? last(cm?.history?.above_20d_pct)), mid: Number(cm?.today?.breadth_50d_pct ?? last(cm?.history?.breadth_50d_pct)), long: Number(cm?.today?.above_200d_pct ?? last(cm?.history?.above_200d_pct)) });
const last = (a: unknown) => (Array.isArray(a) && a.length ? a[a.length - 1] : null);
export function flowsFrom(ax: J): { from: MState; flows: Flow[]; total: number } | null {
  const m = ax?.market, from = m?.state as MState, a = m?.ahead_5_sessions?.[from]; if (!a) return null;
  return { from, total: Number(a.from_count), flows: (["rising", "choppy", "falling"] as MState[]).map((to) => ({ to, count: Number(a.to?.[to]?.count ?? 0), p: Number(a.to?.[to]?.p ?? 0) })) };
}
export function highsLows(cm: J, n = 60): HL[] {
  const h = cm?.history; if (!h?.date) return [];
  return (h.date as string[]).map((d, i) => ({ d, highs: Number(h.new_52w_highs?.[i] ?? 0), lows: Number(h.new_52w_lows?.[i] ?? 0) })).slice(-n);
}
export function spellsFrom(ax: J) {
  const m = ax?.market, st = m?.current_run?.state as MState, rl = m?.run_lengths?.[st]; if (!rl) return null;
  return { state: st, lengths: (rl.lengths as number[]).slice(), current: Number(m.current_run.sessions), median: Number(rl.median), reached: Number(m.current_run.past_runs_that_reached_this_length), longer: Number(m.current_run.of_those_went_longer) };
}

/* ---------------- step 2 ---------------- */
export const MAP_LEVEL = "industry";
/* group pictures read group_history.json (web/tools/build_group_history.py; field guide design/V3_DATA_FIELD_GUIDE_2026-11-16.md) */
const ghRows = (gh: J, level: string) => Object.entries((gh?.levels?.[level]?.rows ?? {}) as Record<string, J>);
const lastOf = (a: unknown) => (Array.isArray(a) && a.length ? a[a.length - 1] : null);
/** a group's move today = the average 1-session move of its latest members (equal weight, as the file's rule) */
export function groupMove(gh: J, members: string[]): number | null { const v = members.map((m) => num(gh?.stocks?.[m]?.ret_1d_pct)).filter((x): x is number => x != null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; }
export function mapGroups(gh: J, level = MAP_LEVEL): { groups: MapGroup[]; sizeBy: string } {
  return { sizeBy: "money traded today", groups: ghRows(gh, level).flatMap(([name, r]) => { const t = num(r?.latest?.turnover_today_cr), mem = (r?.latest?.members ?? []) as string[], mv = groupMove(gh, mem);
    /* how many of its stocks rose, and its best and worst stock that day (the same per-stock moves the group's average is made of) */
    const ms = mem.map((m) => ({ sym: m, move: num(gh?.stocks?.[m]?.ret_1d_pct) })).filter((x): x is { sym: string; move: number } => x.move != null).sort((p, q) => q.move - p.move || (p.sym < q.sym ? -1 : 1));
    return t != null && t > 0 && mv != null ? [{ name, size: t, move: mv, members: mem.length, up: ms.filter((x) => x.move > 0).length, best: ms[0] ?? null, worst: ms[ms.length - 1] ?? null }] : []; }) };
}
/** tonight's industry groups from cloud_groups.json (the price session): 1-session move and actively traded members */
export function todayGroups(cg: J, level = MAP_LEVEL): { name: string; move: number; members: number }[] {
  return ((cg?.levels?.[level]?.rows ?? []) as J[]).filter((r) => num(r.ret_1d_pct) != null && Number(r.members_liquid) > 0).map((r) => ({ name: String(r.name), move: Number(r.ret_1d_pct), members: Number(r.members_liquid) }));
}
export function raceGroups(gh: J, level = MAP_LEVEL, n = 12): { groups: RaceGroup[]; stamps: string[]; of: number } {
  const weeks = ((gh?._meta?.weeks ?? []) as string[]).slice(-n);
  const groups = ghRows(gh, level).flatMap(([name, r]) => { const rk = ((r?.weekly?.rank20 ?? []) as (number | null)[]).slice(-n); return rk.length === n && rk.every((v) => num(v) != null) ? [{ name, ranks: rk as number[], climb: num(r.rank20_change_12_weeks) ?? rk[0]! - rk[n - 1]! }] : []; });
  return { groups, stamps: weeks.map((w) => w), of: Number(gh?.levels?.[level]?.ranked_latest ?? groups.length) };
}
export function dotRowsFrom(gh: J, level = MAP_LEVEL, n = 5): DotRow[] {
  return ghRows(gh, level).filter(([, r]) => num(lastOf(r?.weekly?.rank20)) != null && (r?.latest?.members ?? []).length >= 4).sort((a, b) => lastOf(a[1].weekly.rank20) - lastOf(b[1].weekly.rank20)).slice(0, n)
    .map(([name, r]) => ({ group: name, members: ((r.latest.members ?? []) as string[]).map((sym) => ({ sym, move: num(gh?.stocks?.[sym]?.ret_1d_pct) })).filter((m): m is { sym: string; move: number } => m.move != null) }));
}
export function busyDots(mv: J): BusyDot[] {
  return Object.values((mv?.stocks ?? {}) as Record<string, J>).filter((s) => num(s.vol_x) != null && num(s.ret_pct) != null && s.vol_x > 0).map((s) => ({ sym: String(s.sym), volx: Number(s.vol_x), move: Number(s.ret_pct) }));
}
/** rotation: across = the group's 60-session move minus the market's (rel_strength), up = its change over 4 weeks (momentum); tail = the last 4 weeks */
export function rotation(gh: J, level = MAP_LEVEL, tail = 4): RotGroup[] {
  return ghRows(gh, level).flatMap(([name, r]) => { const w = r?.weekly ?? {}, xs = (w.rel_strength ?? []) as (number | null)[], ys = (w.momentum ?? []) as (number | null)[];
    const x = num(lastOf(xs)), y = num(lastOf(ys)); if (x == null || y == null) return [];
    const t = xs.slice(-(tail + 1), -1).map((v, i) => [v, ys.slice(-(tail + 1), -1)[i]] as [number | null, number | null]).filter((p): p is [number, number] => num(p[0]) != null && num(p[1]) != null).map(([a, b]) => ({ x: a, y: b }));
    return [{ name, x, y, quadrant: String(lastOf(w.quadrant) ?? ""), tail: t }]; });
}

/* ---------------- step 3 ---------------- */
export interface Cand { sym: string; row: J; st: StatusRead; desc: string; strength: number; dist: number }
/** five words (at most) on what the stock is doing, from its row's `why` and state numbers */
export function describe(r: J): string {
  const s = r?.state ?? {}, why = String(r?.playbook?.why ?? ""), id = String(r?.playbook?.id ?? "");
  const n1 = (v: unknown) => (typeof v === "number" ? Math.abs(v).toFixed(1) : "");
  switch (id) {
    /* the same distance measure as the candidate map: under -1 usual daily move = below its high; over +0.5 = above it; else near it */
    case "NEAR_HIGH": { const d = -Number(s.normal_days_under_20d_high); return d < -1 ? "Strong, resting below its high" : d > 0.5 ? "Strong, just above its high" : "Strong, near its high"; }
    case "PULLBACK": return "Strong, pulled back from high";
    case "DAY_TWO": { const m = /up ([\d.]+)% today/.exec(why); return `Up ${m ? m[1] : n1(s.today_normal_days)}% today, busy`; }
    case "MOTION_20": return `Up ${n1(s.move_5d_pct)}% in five days`;
    case "JUST_EXPLODED": { const m = /(\d+) session/.exec(why); return `Big jump ${m ? m[1] : "a few"} days ago`; }
    case "IN_MOTION": return `Up ${n1(s.move_20d_pct)}% in 20 days`;
    case "YOUNG": { const m = /first traded (\d+)/.exec(why); return `Listed ${m ? m[1] : "few"} trading days ago`; }
    case "BOUNCE": { const m = /([\d.]+)% under/.exec(why); return `Down ${m ? m[1] : "far"}% from its high`; }
    default: return "Nothing special going on";
  }
}
/** any kind of setup, in any market state, whose record is "made money" (tier class money) in the engine's board */
export function boardHasMoney(P: J): boolean { return Object.values((P?.board?.matrix ?? {}) as Record<string, Record<string, J>>).some((st) => Object.values(st ?? {}).some((c) => c?.tier_class === "money")); }
export function candidates(P: J, held?: Map<string, Held>): { all: Cand[]; watch: Cand[]; ready: Cand[]; list: Cand[]; closest: Cand[] } {
  const rows = (P?.rows ?? []) as J[];
  const anyMoney = boardHasMoney(P);
  const all = rows.map((r) => ({ sym: String(r.sym), row: r, st: statusOf(r, held, anyMoney), desc: describe(r), strength: Number(r.state?.rs63 ?? 0), dist: -Number(r.state?.normal_days_under_20d_high ?? 0) }));
  const order = (a: Cand, b: Cand) => b.strength - a.strength || (a.sym < b.sym ? -1 : 1);
  const ready = all.filter((c) => c.st.status === "Ready to buy tomorrow").sort(order), watch = all.filter((c) => c.st.status === "Watch").sort(order);
  const heldL = all.filter((c) => c.st.status === "Holding" || c.st.status === "Exit").sort(order);
  const list = [...heldL, ...ready, ...watch];
  /* "the closest two" when nothing is listed: the strongest rows whose kind beats random but whose exit price is too wide, else the strongest rows */
  const closest = list.length ? [] : [...all.filter((c) => c.row.evidence?.tier_class === "beats" || c.row.evidence?.tier_class === "money"), ...all].filter((c, i, a) => a.indexOf(c) === i).sort(order).slice(0, 2);
  return { all, watch, ready, list, closest };
}
export const candDots = (list: Cand[]): CandDot[] => list.map((c) => ({ sym: c.sym, dist: c.dist, strength: c.strength, status: c.st.status }));
/* ---------- tonight's eight (coordinator, 16 Nov): among the Watch names, how many of five plain things line up ----------
   A way to choose what to LOOK at first, not a prediction; the ordering has not been tested (said on the screen). */
export const FIVE = [
  { k: "ready", short: "ready zone", label: "In the ready zone: within 1 usual daily move under its recent high" },
  { k: "strong", short: "strength 90+", label: "Strength 90 or more, of 100 (stock_axes)" },
  { k: "group", short: "group leading", label: "Its group is leading" },
  { k: "buying", short: "steady buying", label: "Signs of steady buying today: 2 or more" },
  { k: "exit", short: "exit holds", label: "Its tight exit usually holds" },
] as const;
export interface Short extends Cand { marks: boolean[]; count: number; axStrength: number; group: { name: string; word: string } | null; hitPct: number | null; hits: number | null; tries: number | null }
export function scoreFive(list: Cand[], ax: J, buyers: J): Short[] {
  const nb = new Map<string, number>(((buyers?.rows ?? []) as J[]).map((r) => [String(r.sym), Number(r.n_signs ?? (r.signs ?? []).length)]));
  return list.map((c) => { const a = ax?.rows?.[c.sym] ?? {}, g = groupOf(ax, c.sym), stv = num(a.rs_velocity?.now), st = a.stop_trust ?? {};
    const marks = [c.dist >= -1 && c.dist <= 0.5, stv != null && stv >= 90, g?.word === "leading", (nb.get(c.sym) ?? 0) >= 2, st.word === "holds usually"];
    return { ...c, marks, count: marks.filter(Boolean).length, axStrength: stv ?? c.strength, group: g ? { name: g.name, word: g.word } : null, hitPct: num(st.hit_within_3_pct), hits: num(st.hits), tries: num(st.entries) }; });
}
/** the eight: Watch names in the ready zone with 3 or more of the five, by count then strength (stock_axes), then symbol; if fewer than 8 qualify, the next by the same order fill in */
export function eightOf(scored: Short[]): { eight: Short[]; rest: Short[]; ready: number; three: number } {
  const ord = (a: Short, b: Short) => b.count - a.count || b.axStrength - a.axStrength || (a.sym < b.sym ? -1 : 1);
  const q = scored.filter((x) => x.marks[0] && x.count >= 3).sort(ord), others = scored.filter((x) => !(x.marks[0] && x.count >= 3)).sort(ord);
  const eight = [...q, ...others].slice(0, 8), set = new Set(eight.map((x) => x.sym));
  return { eight, rest: [...q, ...others].filter((x) => !set.has(x.sym)), ready: scored.filter((x) => x.marks[0]).length, three: q.length };
}
export function funnel(P: J, ax: J, watchN: number, ready: number, three: number, eightN: number): Band[] {
  return [
    { label: "actively traded stocks", count: Object.keys(ax?.rows ?? {}).length, rule: "Rs 5 crore or more traded on a middle day of the last 20, traded most days, and listed at least 63 days" },
    { label: "after removing funds", count: ((P?.rows ?? []) as J[]).length, rule: "funds and index or metal trackers taken out (the studies' fund screen)" },
    { label: "strong, resting near a high, exit price tested", count: watchN, rule: "a kind of setup better than picking at random, with the exit price within the tested limit (the Watch list)" },
    { label: "in the ready zone", count: ready, rule: "within 1 usual daily move under its recent high, at most half a move above it" },
    { label: "3 or more of five things line up", count: three, rule: "ready zone, strength 90+, group leading, signs of steady buying, tight exit usually holds" },
    { label: "tonight's eight", count: eightN, rule: "the first eight by how many line up, then by strength; an ordering that has not been tested" },
  ];
}
/** kinds of setup in tonight's market: rupees made per Rs 100 risked a trade, after costs (per-₹1 figure x 100) */
export function kindRecords(P: J): { id: string; name: string; per100: number | null; trades: number | null; scope: "tonight" | "all" | "untested"; p3r: number | null; tier: string }[] {
  const st = P?.board?.market_state as string, m = P?.board?.matrix ?? {};
  return Object.keys(m).map((id) => { const c = m[id]?.[st] ?? {}, name = String(P.playbooks?.[id]?.name ?? id);
    if (!c.tested) return { id, name, per100: null, trades: null, scope: "untested" as const, p3r: null, tier: String(c.tier_class ?? "not_tested") };
    const pooled = /^pooled/.test(String(c.scope ?? ""));
    if (!pooled) return { id, name, per100: c.net_r_per_trade * 100, trades: c.trades, scope: "tonight" as const, p3r: num(c.p_3r_before_stop_pct), tier: String(c.tier_class) };
    const ts = c.tonight_state; return ts && num(ts.net_r_per_trade) != null ? { id, name, per100: ts.net_r_per_trade * 100, trades: ts.trades ?? null, scope: "tonight" as const, p3r: null, tier: String(c.tier_class) }
      : { id, name, per100: num(c.net_r_per_trade) == null ? null : c.net_r_per_trade * 100, trades: c.trades ?? null, scope: "all" as const, p3r: num(c.p_3r_before_stop_pct), tier: String(c.tier_class) }; });
}
export function ringsFrom(groups: { lanes: { id: string; label: string; closed: number; need: number }[] | null }[]): Ring[] {
  return groups.flatMap((g) => (g.lanes ?? []).map((l) => ({ id: l.id, label: plain(l.label), closed: l.closed, need: l.need })));
}

/** Step 3 rings: the three tests that check tonight's kinds (the leader lanes) one by one, every other test as one ring */
export const LEADER_LANES = ["NEARHIGH_95", "MOTION_20", "LEADER_95"];
export function stepRings(all: Ring[]): Ring[] {
  const lead = LEADER_LANES.map((id) => all.find((r) => r.id === id)).filter((r): r is Ring => !!r), rest = all.filter((r) => !LEADER_LANES.includes(r.id));
  return rest.length ? [...lead, { id: "OTHER", label: `${rest.length} other tests`, closed: rest.reduce((s, r) => s + r.closed, 0), need: rest.reduce((s, r) => s + r.need, 0) }] : lead;
}

/* ---------------- step 4 ---------------- */
export const entryOf = (p: J) => (p?.entry_kind === "NEXT_OPEN" ? Number(p.reference_entry) : Number(p?.trigger ?? p?.reference_entry));
export const entryLabel = (p: J) => (p?.entry_kind === "NEXT_OPEN" ? "buy at open, about" : "buy above");
export function tradeOf(r: J, reference: boolean): TradeDraw | null {
  const p = r?.plan; if (!p || num(p.stop) == null || num(p.plus3r) == null) return null;
  const e = entryOf(p), shares = Number(p.shares ?? 0);
  return { entry: e, stop: Number(p.stop), target: Number(p.plus3r), shares, riskRs: Number(p.risk_rs ?? shares * (e - p.stop)), aimRs: shares * (Number(p.plus3r) - e), entryLabel: entryLabel(p), reference };
}
export function groupOf(ax: J, sym: string): { name: string; kind: "theme" | "industry"; rank: number; of: number; word: string; move: number | null } | null {
  const g = ax?.rows?.[sym]?.backdrop?.group; if (!g?.name) return null;
  const pool = ax?.market?.groups?.[g.kind === "industry" ? "industries" : "themes"]?.[g.name];
  return { name: String(g.name), kind: g.kind === "industry" ? "industry" : "theme", rank: Number(g.rank), of: Number(g.of), word: String(pool?.word ?? ""), move: num(pool?.move_20d_median_pct) };
}
export function peers(P: J, ax: J, gh: J, sym: string) {
  const g = groupOf(ax, sym);
  /* group_history.json first: the stock's industry group there (its latest members), else its theme group there */
  const hit = (["industry", "theme"] as const).map((lvl) => { const e = ghRows(gh, lvl).find(([, r]) => (r?.latest?.members ?? []).includes(sym)); return e ? { lvl, name: e[0], row: e[1] } : null; }).find((x) => x) ?? null;
  if (hit) {
    const { lvl, row } = hit;
    const members = ((row.latest.members ?? []) as string[]).map((m) => ({ sym: m, move: num(gh?.stocks?.[m]?.ret_20d_pct) })).filter((m): m is { sym: string; move: number } => m.move != null);
    const groups = ghRows(gh, lvl).flatMap(([name, r]) => { const v = num(lastOf(r?.weekly?.ret20_pct)); return v == null ? [] : [{ name, move: v }]; });
    return { group: hit.name, members, groups };
  }
  if (!g) return null;
  /* group_history.json missing: members from stock_axes rows, moves from the engine's rows */
  const rows = (P?.rows ?? []) as J[];
  const members = rows.filter((r) => (g.kind === "theme" ? ax?.rows?.[r.sym]?.theme === g.name : ax?.rows?.[r.sym]?.industry === g.name) && num(r.state?.move_20d_pct) != null).map((r) => ({ sym: String(r.sym), move: Number(r.state.move_20d_pct) }));
  const pool = ax?.market?.groups?.[g.kind === "industry" ? "industries" : "themes"] ?? {};
  return { group: g.name, members, groups: Object.entries(pool as Record<string, J>).filter(([, v]) => v && num(v.move_20d_median_pct) != null).map(([name, v]) => ({ name, move: Number(v.move_20d_median_pct) })) };
}
export function rulesOf(r: J, horizon = 40): Rule[] {
  const p = r?.plan; if (!p) return [];
  const e = entryOf(p), risk = e - Number(p.stop);
  return [
    { day: 0, text: p.entry_kind === "NEXT_OPEN" ? "buy at the open" : `buy if it trades above ₹${e.toFixed(2)}`, tone: "ink" },
    { day: null, text: `exit on a close under ₹${Number(p.stop).toFixed(2)}`, tone: "amber" },
    { day: null, text: `sell half at ₹${Number(p.plus3r).toFixed(2)}`, tone: "teal" },
    { day: null, text: `above ₹${(e + 2 * risk).toFixed(2)}: trail under the 5-day low`, tone: "ink" },
    { day: horizon, text: "out at the latest", tone: "ink" },
  ];
}
/** "What would change the plan": three facts with their numbers */
export function changes(P: J, r: J): string[] {
  const m = P?.market, b = Number(m?.breadth_pct_above_50d_average), fall = Number(m?.thresholds?.falling_at_or_below_pct ?? 40);
  const p = r?.plan ?? {}, e = entryOf(p), riskPct = ((e - Number(p.stop)) / e) * 100, nd = Number(r?.state?.normal_day_pct), lim = 2.5 * nd;
  return [
    `Market turns Hurting: ${Math.round(fall)} of 100 or fewer in an uptrend (now ${Math.round(b)}).`,
    `A close under the exit price, ₹${Number(p.stop).toFixed(2)}.`,
    `Exit price over ${lim.toFixed(1)}% under the buy price (tested limit); now ${riskPct.toFixed(1)}%.`,
  ];
}

/* ---------------- step 5 ---------------- */
export function setupCounts(F: J, board: J): { total: number; money: number; beats: number } | null {
  const t = num(F?._meta?.lab_title_numbers?.rows_total), m = num(F?._meta?.lab_title_numbers?.rows_edge), b = num(board?.lead?.lead_rows);
  return t == null || m == null || b == null ? null : { total: t, money: m, beats: b };
}
/** the headline results before and after the 16 Nov trap removal (findings.json), rupees per Rs 100 risked a trade */
export function correctionPairs(F: J): Pair[] {
  const f = F?.findings ?? {}, im = f.in_motion_20?.numbers, fc = f.first_entry_contamination?.numbers, out: Pair[] = [];
  if (im && num(im.net_per_trade) != null && num(im.corrected_net_per_trade) != null) out.push({ label: "Already running hard", before: im.net_per_trade * 100, after: im.corrected_net_per_trade * 100 });
  const L: [string, string][] = [["study3.PI", "Insider or promoter buying"], ["study3.C3R", "Three big days a year"], ["study3.OWNER_COMBO", "Your combination"]];
  for (const [k, label] of L) if (fc && num(fc[`${k}.with`]) != null && num(fc[`${k}.without`]) != null) out.push({ label, before: fc[`${k}.with`] * 100, after: fc[`${k}.without`] * 100 });
  return out;
}
/** every study row with a likely range for its own result a day (findings.json own_per_day with _lo/_hi), rupees per Rs 100 risked a day */
export function results(F: J, P: J): Result[] {
  const f = F?.findings ?? {}, out: Result[] = [];
  for (const [id, x] of Object.entries(f as Record<string, J>)) {
    const n = x?.numbers; if (!n) continue;
    const pre = num(n.corrected_own_per_day) != null ? "corrected_own_per_day" : "own_per_day";
    const mean = num(n[pre]), lo = num(n[`${pre}_lo`]), hi = num(n[`${pre}_hi`]); if (mean == null || lo == null || hi == null) continue;
    out.push({ id, label: resultLabel(id, x, P), mean: mean * 100, lo: lo * 100, hi: hi * 100 });
  }
  return out;
}
const RLAB: Record<string, string> = { stalk_list: "Top 12 of the watch list", stalk_fires: "Watch list, when it fires", rule_first_push: "First push", rule_quiet_buying: "Quiet steady buying", rule_tight_above_cost: "Tight, above cost", rule_ignition: "Ignition day", rule_ignition_gated: "Ignition day, good market", rule_group_push: "Group push", leaders: "Strongest stocks", in_motion_20: "Already running hard", tightness: "Tightest stocks" };
function resultLabel(id: string, x: J, P: J): string {
  const m = /^type_([A-Z_]+)_(rising|choppy|falling)$/.exec(id);
  if (m) return `${P?.playbooks?.[m[1]!]?.name ?? m[1]} · ${marketWord(m[2]!).toLowerCase()} market`;
  return RLAB[id] ?? plain(String(x?.name ?? x?.study ?? id));
}

/* ---------------- dates ---------------- */
export function dateLine(dd: J): { prices: string | null; older: string | null } { return { prices: dd?.prices ?? null, older: dd?.nightly ?? null }; }

/* ---------------- outcome_shapes.json (web/tools/build_outcome_shapes.py): dot pile and path fan per kind of setup x market state ---------------- */
export interface ShapeCell { trades: number; stocks: number; too_few: boolean; dot_pile: J | null; path_fan: J | null }
export interface Shapes { id: string; name: string; state: string; seasoned: ShapeCell | null; all: ShapeCell | null; newlyPct: number | null; nullReason: string | null; asOf?: string; through?: string }
export const SHAPES_MISSING = "outcome_shapes.json is not on file here";
export function shapesOf(os: J, id: string, state: string): Shapes | null {
  if (!os) return { id, name: id, state, seasoned: null, all: null, newlyPct: null, nullReason: SHAPES_MISSING };
  const pb = os?.playbooks?.[id]; if (!pb) return null;
  const c = pb.states?.[state];
  return { id, name: String(pb.name ?? id), state, seasoned: c?.seasoned ?? null, all: c?.all_stocks ?? null, newlyPct: num(c?.newly_liquid_share_pct), nullReason: pb.states ? null : String(pb.null_reason ?? "no trade record for this kind of setup"), asOf: os?._meta?.session, through: os?._meta?.window?.last_outcome_session };
}
/** the kind of setup most of tonight's listed stocks are in (ties: first in the file's order) */
export function mainKind(list: Cand[]): string | null { const n: Record<string, number> = {}; for (const c of list) n[c.row.playbook.id] = (n[c.row.playbook.id] ?? 0) + 1; return Object.entries(n).sort((a, b) => b[1] - a[1])[0]?.[0] ?? null; }


/* ---------------- track_record.json (web/tools/build_track_record.py; design/TRACK_RECORD_FIELD_GUIDE_2026-11-16.md): the call timeline ---------------- */
export function callsOf(tr: J): { id: string; sym: string; lane: string; day: string; status: string; basis: string; pct: number | null; avg: number | null }[] {
  return ((tr?.recent_calls ?? []) as J[]).filter((c) => c?.provenance?.first_session).map((c) => ({ id: String(c.id), sym: String(c.symbol), lane: String(c.lane ?? c.setup ?? ""), day: String(c.provenance.first_session), status: String(c.status), basis: String(c.result?.basis ?? ""),
    pct: num(c.result?.pct_of_entry), avg: num(c.same_day_average_stock?.average_stock_pct) }));
}
