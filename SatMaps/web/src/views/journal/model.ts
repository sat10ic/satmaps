/* Your trades against your plan (design/TRADE_JOURNAL_SPEC_2026-11-23.md, 23 Nov 2026): the data model, plan-fill matching (spec 6.4)
   and the four leak meters (spec 7). Pure functions: the screen, the tests and nothing else call them. Rupees are before charges.
   Every leak amount is a positive cost, dated on the day it happened, so a window is a sum of dated amounts. */

export const SCHEMA = "satmaps-journal-1";
export type Side = "BUY" | "SELL";
export type EntryKind = "buy_above" | "next_open" | "limit";
export interface Revision { at: string; field: string; from: number | string | null; to: number | string | null }
export interface ToolPlan { file: "poly_read.json"; session: string; playbook_id: string; entry: number; stop: number; shares: number; risk_rs: number; plus3r: number | null }
export interface Plan {
  plan_id: string; created_at: string; updated_at: string; symbol: string; plan_date: string; valid_sessions: number;
  entry_kind: EntryKind; buy_price: number; exit_price: number; exit_basis: "close" | "intraday"; max_fill: number | null;
  shares: number; risk_rs: number; lane: string; reason: string; tool_plan?: ToolPlan | null;
  account_rs: number; risk_pct: number; revisions: Revision[];
}
export interface Fill {
  fill_id: string; symbol: string; exchange: "NSE" | "BSE"; side: Side; qty: number; price: number;
  /** "YYYY-MM-DD" or "YYYY-MM-DDTHH:MM:SS" (IST) */
  traded_at: string; order_id?: string | null; product?: string | null; source: string; imported_at: string; updated_at: string;
}
export type FieldKey = "symbol" | "side" | "qty" | "price" | "date" | "time" | "trade_id" | "order_id" | "exchange" | "product";
export type DateFmt = "ymd" | "dmy" | "mdy" | "dmony";
export interface Mapping { name: string; signature: string; cols: Partial<Record<FieldKey, number>>; sides: Record<string, Side>; date_format: DateFmt }
export interface Settings {
  account_rs: number; risk_pct: number; week_cap: number; entry_tol: number; late_sessions: number;
  size_lo: number; size_hi: number; micro: number; valid_sessions: number;
}
export interface Journal {
  schema: typeof SCHEMA; plans: Plan[]; fills: Fill[]; mappings: Mapping[]; settings: Settings;
  /** manual matches: trade key (its first buy's fill_id) -> plan_id, or "none" to unmatch */
  matches: Record<string, string>;
  /** fill ids marked "ignore" in the tray */
  ignored: string[];
  meta: { last_export: string | null; updated_at: string | null; changed_since_export: boolean };
}
/** one daily bar (lib/bars Bar without volume) */
export interface Px { t: string; o: number; h: number; l: number; c: number }
export type Prices = Record<string, Px[] | undefined>;

/* Defaults (spec 7.6, with the main session's choices of 23 Nov 2026): risk 1% = the plan step's sizing (poly_read.json _meta.inputs),
   weekly cap 8 = config/risk.json max_trades_per_week. The tolerances are the owner's settings, not tested numbers. */
export const DEFAULTS: Settings = { account_rs: 150000, risk_pct: 1, week_cap: 8, entry_tol: 0.10, late_sessions: 1, size_lo: 0.8, size_hi: 1.25, micro: 0.5, valid_sessions: 3 };
export const emptyJournal = (): Journal => ({ schema: SCHEMA, plans: [], fills: [], mappings: [], settings: { ...DEFAULTS }, matches: {}, ignored: [], meta: { last_export: null, updated_at: null, changed_since_export: false } });

export type LeakKind = "exit" | "entry" | "size" | "count";
export const LEAKS: LeakKind[] = ["exit", "entry", "size", "count"];
export const LEAK_LABEL: Record<LeakKind, string> = { exit: "Sold late", entry: "Bought late", size: "Size off plan", count: "Too many trades" };
export const LEAK_VERB: Record<LeakKind, string> = { exit: "Selling late", entry: "Buying late", size: "Sizing off plan", count: "Too many trades" };
export interface Leak { kind: LeakKind; date: string; rs: number; sym: string; key: string }

/* ---------------- small helpers ---------------- */
const EPS = 1e-9;
export const dateOf = (s: string) => s.slice(0, 10);
export const hasTime = (s: string) => /T\d{2}:\d{2}/.test(s);
export const r2 = (v: number) => Math.round(v * 100) / 100;
const sum = (a: number[]) => a.reduce((s, v) => s + v, 0);
const addDays = (iso: string, n: number) => { const d = new Date(`${iso}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const weekday = (iso: string) => new Date(`${iso}T00:00:00Z`).getUTCDay();
/** Monday of the week (Monday to Sunday) holding this date */
export const mondayOf = (iso: string) => addDays(iso, -((weekday(iso) + 6) % 7));
/** first index with dates[i] >= d (dates sorted); dates.length when none */
export function lowerBound(dates: string[], d: string): number { let lo = 0, hi = dates.length; while (lo < hi) { const m = (lo + hi) >> 1; if (dates[m]! < d) lo = m + 1; else hi = m; } return lo; }
/** sessions from a to b (b on or after a): the symbol's NSE trading days when its bars are on file, else Monday to Friday */
export function sessionsBetween(a: string, b: string, dates: string[] | null): number {
  if (b < a) return -sessionsBetween(b, a, dates);
  if (dates && dates.length && a >= dates[0]! && b <= addDays(dates[dates.length - 1]!, 7)) return lowerBound(dates, b) - lowerBound(dates, a);
  let n = 0; for (let d = a; d < b; d = addDays(d, 1)) { const w = weekday(d); if (w !== 0 && w !== 6) n++; } return n;
}
/** the plan's value of a price field as it stood at time t: revisions after t undone, newest first */
export function valueAt(p: Plan, field: "buy_price" | "exit_price" | "max_fill" | "shares", t: string): number | null {
  let v = p[field] as number | null;
  for (const r of [...p.revisions].filter((x) => x.field === field && x.at > t).sort((x, y) => (x.at < y.at ? 1 : -1))) v = r.from as number | null;
  return v;
}
/** the exit price in force for a session: the latest revision before that session opens, never below the original (spec 6.4 rule 8) */
export const exitInForce = (p: Plan, s0: number, session: string) => Math.max(s0, valueAt(p, "exit_price", `${session}T09:15:00`) ?? s0);
/** the plan step's sizing (poly_read.json _meta.inputs.sizing): floor(min(account x risk% / (buy - exit), account x 25% / buy)) */
export function sizeByRule(account: number, riskPct: number, buy: number, exit: number, capPct = 25): number {
  if (!(buy > exit) || !(buy > 0)) return 0; return Math.max(0, Math.floor(Math.min((account * riskPct) / 100 / (buy - exit), (account * capPct) / 100 / buy) + EPS));
}
export const riskOf = (p: Pick<Plan, "shares" | "buy_price" | "exit_price">) => r2(p.shares * (p.buy_price - p.exit_price));
/** plan validation (spec 6.1): empty list = valid */
export function planProblems(p: Pick<Plan, "symbol" | "buy_price" | "exit_price" | "shares" | "max_fill" | "reason">): string[] {
  const out: string[] = [];
  if (!/^[A-Z0-9&_-]{1,20}$/.test(p.symbol)) out.push("Symbol: letters and numbers only.");
  if (!(p.buy_price > 0)) out.push("Buy price must be above 0.");
  if (!(p.exit_price < p.buy_price)) out.push("Exit price must be below the buy price.");
  if (!(p.shares > 0) || !Number.isInteger(p.shares)) out.push("Shares must be a whole number above 0.");
  if (p.max_fill != null && !(p.max_fill >= p.buy_price)) out.push("Highest price you'd pay must be at or above the buy price.");
  if (p.reason.length > 140) out.push("Reason: at most 140 characters.");
  return out;
}

/* ---------------- trades (episodes) and matching, spec 6.4 ---------------- */
export type MatchHow = "rule" | "manual" | "after";
export interface EntryM { b: number; bSrc: "plan" | "open" | "estimate"; gap: number; aboveMax: boolean; off: boolean; rs: number; date: string }
export interface ExitM {
  s: number; d0: string | null; k: number | null; below: number; rs: number; late: boolean; gap: boolean; noPrices: boolean;
  open: boolean; pending: number; lastClose: number | null; lastDate: string | null; parts: { date: string; rs: number }[];
}
export interface SizeM { A: number; vsPlan: number; vsRule: number; off: boolean; micro: boolean; bigger: boolean; rs: number; saved: number; open: boolean; mark: number | null; date: string }
export interface Trade {
  key: string; symbol: string; fills: Fill[]; open: boolean; firstDate: string; lastDate: string; buyTime: string; timeUnknown: boolean;
  Q: number; f: number; sold: number; x: number | null; held: number; cost: number; proceeds: number; result: number | null; mark: number | null;
  plan: Plan | null; how: MatchHow | null; b: number | null; s0: number | null; r: number | null; R: number | null; P: number | null; m: number | null;
  entry: EntryM | null; exit: ExitM | null; size: SizeM | null; overCap: boolean; offPlan: boolean; week: string;
}
export interface TrayItem { kind: "orphan" | "noplan"; fill: Fill; key?: string }
export interface PlanStatus { plan: Plan; status: "matched" | "waiting" | "not taken"; key?: string }
export interface Week { monday: string; count: number; over: number; overRs: number; overMade: number; busiest: string | null; busiestN: number }
export interface Analysis {
  trades: Trade[]; tray: TrayItem[]; plans: PlanStatus[]; leaks: Leak[]; greys: { kind: LeakKind; date: string; rs: number; sym: string; note: string }[];
  weeks: Map<string, Week>; asOf: string; lastFill: string | null; lastClose: string | null; settings: Settings;
}

const ts = (f: Fill) => f.traded_at;
/** the fills grouped into trades: per symbol in time order, a trade opens at a BUY with no shares held and closes when shares return to zero (rule 1);
    a SELL with no open trade is an orphan for the tray (rule 5) */
export function episodes(fills: Fill[], ignored: Set<string> = new Set()): { eps: Fill[][]; closed: boolean[]; orphans: Fill[] } {
  const by = new Map<string, { f: Fill; i: number }[]>();
  fills.forEach((f, i) => { if (ignored.has(f.fill_id)) return; const a = by.get(f.symbol) ?? []; a.push({ f, i }); by.set(f.symbol, a); });
  const eps: Fill[][] = [], closed: boolean[] = [], orphans: Fill[] = [];
  for (const arr of by.values()) {
    /* same moment (or same day with no time): buys before sells, then file order */
    arr.sort((a, b) => (ts(a.f) < ts(b.f) ? -1 : ts(a.f) > ts(b.f) ? 1 : a.f.side !== b.f.side ? (a.f.side === "BUY" ? -1 : 1) : a.i - b.i));
    let held = 0, cur: Fill[] | null = null, ci = -1;
    for (const { f } of arr) {
      if (f.side === "BUY") { if (held === 0 || !cur) { cur = [f]; eps.push(cur); closed.push(false); ci = eps.length - 1; } else cur.push(f); held += f.qty; }
      else if (!cur || held <= 0) orphans.push(f);
      else { cur.push(f); held -= f.qty; if (held <= 0) { held = 0; closed[ci] = true; cur = null; } } /* fable: a sell larger than the holding closes the trade; the extra shares are not tracked */
    }
  }
  return { eps, closed, orphans };
}

const avg = (fs: Fill[]) => { const q = sum(fs.map((f) => f.qty)); return q ? sum(fs.map((f) => f.qty * f.price)) / q : 0; };

/** the whole read of the store against the prices on file (spec 6.4 and 7). asOf = the later of the last fill and the last close used, else today */
export function analyse(j: Journal, prices: Prices = {}, today?: string): Analysis {
  const S = { ...DEFAULTS, ...j.settings };
  const ign = new Set(j.ignored), { eps, closed, orphans } = episodes(j.fills, ign);
  const order = eps.map((e, i) => ({ e, c: closed[i]! })).sort((a, b) => (ts(a.e[0]!) < ts(b.e[0]!) ? -1 : ts(a.e[0]!) > ts(b.e[0]!) ? 1 : 0));
  const used = new Set<string>(), planById = new Map(j.plans.map((p) => [p.plan_id, p]));
  const trades: Trade[] = [];
  for (const { e, c } of order) {
    const first = e[0]!, sym = first.symbol, bars = prices[sym] ?? null, dates = bars ? bars.map((b) => b.t) : null;
    const timeUnknown = !hasTime(first.traded_at), buyTime = timeUnknown ? `${dateOf(first.traded_at)}T15:30:00` : first.traded_at;
    const firstDate = dateOf(first.traded_at), lastDate = dateOf(e[e.length - 1]!.traded_at), key = first.fill_id;
    /* matching: a manual match wins (rule 6); else same symbol, written before the first buy, first buy within valid sessions of plan_date; latest written wins (rules 2-3) */
    let plan: Plan | null = null, how: MatchHow | null = null; const man = j.matches[key];
    if (man === "none") { plan = null; }
    else if (man && planById.has(man)) { plan = planById.get(man)!; how = plan.created_at < buyTime ? "manual" : "after"; }
    else {
      const cand = j.plans.filter((p) => !used.has(p.plan_id) && p.symbol === sym && p.created_at < buyTime && firstDate >= p.plan_date
        && sessionsBetween(p.plan_date, firstDate, dates) < Math.max(1, p.valid_sessions || S.valid_sessions) && !Object.values(j.matches).includes(p.plan_id));
      cand.sort((a, b) => (a.created_at < b.created_at ? 1 : -1));
      if (cand[0]) { plan = cand[0]; how = "rule"; }
    }
    if (plan) used.add(plan.plan_id);
    const buys = e.filter((f) => f.side === "BUY"), sells = e.filter((f) => f.side === "SELL");
    const Q = sum(buys.map((f) => f.qty)), f = avg(buys), sold = sum(sells.map((x) => x.qty)), x = sold ? avg(sells) : null, held = c ? 0 : Math.max(0, Q - sold);
    const cost = sum(buys.map((b) => b.qty * b.price)), proceeds = sum(sells.map((s) => s.qty * s.price));
    const last = bars && bars.length ? bars[bars.length - 1]! : null;
    const t: Trade = { key, symbol: sym, fills: e, open: !c, firstDate, lastDate, buyTime, timeUnknown, Q, f, sold, x, held, cost, proceeds,
      result: c ? proceeds - cost : null, mark: !c && last ? proceeds + held * last.c - cost : null,
      plan, how, b: null, s0: null, r: null, R: null, P: null, m: null, entry: null, exit: null, size: null, overCap: false, offPlan: false, week: mondayOf(firstDate) };
    if (plan) {
      const s0 = valueAt(plan, "exit_price", buyTime) ?? plan.exit_price, bPlan = valueAt(plan, "buy_price", buyTime) ?? plan.buy_price;
      const P = valueAt(plan, "shares", buyTime) ?? plan.shares, m = valueAt(plan, "max_fill", buyTime);
      const openBar = plan.entry_kind === "next_open" && bars ? bars.find((b) => b.t === firstDate) : undefined;
      const b = openBar ? openBar.o : bPlan;
      /* fable: an open gapped under the exit price makes b - s0 non-positive; the plan's own estimate stands in for the planned risk a share */
      const r = b - s0 > EPS ? b - s0 : bPlan - s0, R = P * r;
      Object.assign(t, { b, s0, r, R, P, m });
      /* 7.1 bought late (plans written after the buy are left out of entry and size, rule 6) */
      if (how !== "after") {
        const gap = (f - b) / r, aboveMax = m != null && buys.some((y) => y.price > m + EPS), off = gap > S.entry_tol + EPS || aboveMax;
        t.entry = { b, bSrc: openBar ? "open" : plan.entry_kind === "next_open" ? "estimate" : "plan", gap, aboveMax, off, rs: off ? Math.min(Q, P) * Math.max(0, f - b) : 0, date: firstDate };
      }
      t.exit = exitOf(t, plan, s0, r, P, sells, bars, S);
      if (how !== "after") {
        const A = Q * (f - s0), acct = plan.account_rs || S.account_rs, rp = plan.risk_pct || S.risk_pct;
        const vsPlan = A / R, vsRule = A / ((acct * rp) / 100), off = vsPlan < S.size_lo - EPS || vsPlan > S.size_hi + EPS;
        const v = c && x != null ? (Q - P) * (x - f) : 0, mk = !c && last ? (Q - P) * (last.c - f) : null;
        t.size = { A, vsPlan, vsRule, off, micro: vsRule < S.micro - EPS, bigger: vsRule > S.size_hi + EPS, rs: c && off ? Math.max(0, -v) : 0, saved: c && off ? Math.max(0, v) : 0, open: !c, mark: mk, date: lastDate };
      }
    }
    trades.push(t);
  }
  /* 7.4 too many trades: new trades = first buys (adds do not count, No plan trades do), Monday-to-Sunday weeks; the (C+1)th and later are over the cap */
  const weeks = new Map<string, Week>(), byWeek = new Map<string, Trade[]>();
  for (const t of trades) { const a = byWeek.get(t.week) ?? []; a.push(t); byWeek.set(t.week, a); }
  const leaks: Leak[] = [], greys: Analysis["greys"] = [];
  for (const [wk, ts0] of byWeek) {
    const over = ts0.slice(S.week_cap); over.forEach((t) => { t.overCap = true; });
    const closedOver = over.filter((t) => t.result != null), tot = sum(closedOver.map((t) => t.result!));
    const days = new Map<string, number>(); ts0.forEach((t) => days.set(t.firstDate, (days.get(t.firstDate) ?? 0) + 1));
    const busy = [...days.entries()].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))[0];
    const lastClose = closedOver.map((t) => t.lastDate).sort().at(-1) ?? wk;
    weeks.set(wk, { monday: wk, count: ts0.length, over: over.length, overRs: Math.max(0, -tot), overMade: Math.max(0, tot), busiest: busy ? busy[0] : null, busiestN: busy ? busy[1] : 0 });
    if (tot < 0) leaks.push({ kind: "count", date: lastClose, rs: -tot, sym: closedOver.map((t) => t.symbol).join(", "), key: wk });
    else if (tot > 0) greys.push({ kind: "count", date: lastClose, rs: tot, sym: closedOver.map((t) => t.symbol).join(", "), note: "trades past the cap made" });
  }
  for (const t of trades) {
    if (t.entry && t.entry.rs > 0) leaks.push({ kind: "entry", date: t.entry.date, rs: t.entry.rs, sym: t.symbol, key: t.key });
    if (t.exit) for (const p of t.exit.parts) { if (p.rs <= 0) continue; if (t.exit.late) leaks.push({ kind: "exit", date: p.date, rs: p.rs, sym: t.symbol, key: t.key }); else greys.push({ kind: "exit", date: p.date, rs: p.rs, sym: t.symbol, note: "already under the exit price when the plan allowed the sale" }); }
    if (t.size && t.size.rs > 0) leaks.push({ kind: "size", date: t.size.date, rs: t.size.rs, sym: t.symbol, key: t.key });
    if (t.size && t.size.saved > 0) greys.push({ kind: "size", date: t.size.date, rs: t.size.saved, sym: t.symbol, note: "sizing off plan also saved" });
    t.offPlan = !!t.plan && (!!t.entry?.off || !!t.exit?.late || !!t.size?.off || t.overCap);
    if (!t.plan && t.overCap) t.offPlan = false;
  }
  leaks.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
  /* plans: matched, still waiting, or not taken (rule 7; never deleted) */
  const matchedKey = new Map(trades.filter((t) => t.plan).map((t) => [t.plan!.plan_id, t.key]));
  const lastFill = j.fills.filter((f) => !ign.has(f.fill_id)).map((f) => dateOf(f.traded_at)).sort().at(-1) ?? null;
  const closes = Object.entries(prices).filter(([s]) => trades.some((t) => t.symbol === s)).map(([, b]) => b?.at(-1)?.t).filter((d): d is string => !!d).sort();
  const lastClose = closes.at(-1) ?? null;
  const asOf = [lastFill, lastClose].filter((d): d is string => !!d).sort().at(-1) ?? today ?? new Date().toISOString().slice(0, 10);
  const plans: PlanStatus[] = j.plans.map((p) => {
    const k = matchedKey.get(p.plan_id); if (k) return { plan: p, status: "matched", key: k };
    const dates = prices[p.symbol]?.map((b) => b.t) ?? null;
    return { plan: p, status: sessionsBetween(p.plan_date, asOf, dates) < (p.valid_sessions || S.valid_sessions) ? "waiting" : "not taken" };
  });
  const tray: TrayItem[] = [...orphans.map((f) => ({ kind: "orphan" as const, fill: f })), ...trades.filter((t) => !t.plan).map((t) => ({ kind: "noplan" as const, fill: t.fills[0]!, key: t.key }))];
  return { trades, tray, plans, leaks, greys, weeks, asOf, lastFill, lastClose, settings: S };
}

/* 7.2 sold late: d0 = the first session after the first buy whose close (low, for intraday) is under the exit price in force; selling at the d0 close
   or within late_sessions after it is on time; k = sessions late. Rupees = the shares sold under s (up to P) x (s - price), dated on those sells. */
function exitOf(t: Trade, plan: Plan, s0: number, r: number, P: number, sells: Fill[], bars: Px[] | null, S: Settings): ExitM {
  const last = bars && bars.length ? bars[bars.length - 1]! : null;
  const base: ExitM = { s: s0, d0: null, k: null, below: 0, rs: 0, late: false, gap: false, noPrices: false, open: t.open, pending: 0, lastClose: last?.c ?? null, lastDate: last?.t ?? null, parts: [] };
  const under = (s: number) => {
    let left = P; const xs = sells.filter((y) => y.price < s - EPS), parts: ExitM["parts"] = [];
    for (const y of xs) { const q = Math.min(y.qty, Math.max(0, left)); left -= q; parts.push({ date: dateOf(y.traded_at), rs: q * (s - y.price) }); }
    const qb = sum(xs.map((y) => y.qty)), xb = qb ? avg(xs) : 0;
    return { parts, below: qb ? (s - xb) / r : 0, rs: sum(parts.map((p) => p.rs)) };
  };
  if (!bars || !bars.length) {
    /* no prices on file: k cannot be counted, the whole amount under the exit price counts as late (owner decision 4, spec 12) */
    const u = under(s0); if (u.rs <= 0) return { ...base, noPrices: true };
    return { ...base, noPrices: true, late: true, ...u };
  }
  const dates = bars.map((b) => b.t), start = lowerBound(dates, addDays(t.firstDate, 1));
  const endIdx = t.open ? bars.length - 1 : Math.min(bars.length - 1, lowerBound(dates, t.lastDate));
  let d0 = -1, s = s0;
  for (let i = start; i <= endIdx; i++) { const bi = bars[i]!, si = exitInForce(plan, s0, bi.t); if ((plan.exit_basis === "intraday" ? bi.l : bi.c) < si - EPS) { d0 = i; s = si; break; } }
  if (d0 < 0) return base;
  const k = Math.max(0, endIdx - d0 - S.late_sessions), u = under(s);
  const pending = t.open && last ? Math.min(t.held, P) * Math.max(0, s - last.c) : 0;
  return { ...base, s, d0: dates[d0]!, k, late: k >= 1, gap: k === 0 && u.rs > 0, pending, ...u };
}

/* ---------------- windows, verdict, hero ---------------- */
export type Win = "4w" | "13w" | "all";
export const WIN_DAYS: Record<Win, number | null> = { "4w": 28, "13w": 91, all: null };
export const winStart = (asOf: string, w: Win) => (WIN_DAYS[w] == null ? null : addDays(asOf, -(WIN_DAYS[w]! - 1)));
export const WIN_PHRASE: Record<Win, string> = { "4w": "in the last 4 weeks", "13w": "in the last 13 weeks", all: "across all your trades" };
export const inWin = (d: string, start: string | null) => start == null || d >= start;
export const tradeInWin = (t: Trade, start: string | null) => t.open || inWin(t.lastDate, start);

export interface WinRead {
  start: string | null; trades: Trade[]; hero: { kind: LeakKind; rs: number }[]; result: number | null; closedN: number;
  word: "No trades" | "Past your exit" | "Leaking" | "On plan"; tone: "grey" | "amber" | "teal"; say: string; past: Trade[];
  off: number; noPlan: number; weeksOver: number;
}
export const inr = (v: number) => `${v < 0 ? "−" : ""}₹${Math.round(Math.abs(v)).toLocaleString("en-IN")}`;
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const dShort = (iso: string) => `${Number(iso.slice(8, 10))} ${MON[Number(iso.slice(5, 7)) - 1]}`;

/** the face read for one window: verdict word and sentence (spec 2, checked in order), hero bars (7.5), result of closed trades */
export function readWindow(a: Analysis, w: Win, plansSaved = 0): WinRead {
  const start = winStart(a.asOf, w), trades = a.trades.filter((t) => tradeInWin(t, start));
  const hero = LEAKS.map((kind) => ({ kind, rs: sum(a.leaks.filter((l) => l.kind === kind && inWin(l.date, start)).map((l) => l.rs)) }));
  const ranked = [...hero].sort((x, y) => y.rs - x.rs);
  const closedT = trades.filter((t) => t.result != null && inWin(t.lastDate, start));
  const result = closedT.length ? sum(closedT.map((t) => t.result!)) : null;
  const past = trades.filter((t) => t.open && t.exit && t.exit.late && t.exit.k != null);
  const off = trades.filter((t) => t.offPlan).length, noPlan = trades.filter((t) => !t.plan).length;
  const weeksOver = [...a.weeks.values()].filter((wk) => wk.over > 0 && (start == null || addDays(wk.monday, 6) >= start)).length;
  const ph = WIN_PHRASE[w], N = trades.length;
  const base = { start, trades, hero: ranked, result, closedN: closedT.length, past, off, noPlan, weeksOver };
  if (!N) return { ...base, word: "No trades", tone: "grey", say: plansSaved && !a.trades.length ? `${plansSaved} plan${plansSaved === 1 ? "" : "s"} written, no fills yet.` : `No trades on file ${w === "all" ? "yet" : `for the last ${w === "4w" ? "4" : "13"} weeks`}.` };
  if (past.length) { const p = past[0]!, e = p.exit!; return { ...base, word: "Past your exit", tone: "amber", say: pastLine(p, e) }; }
  if (off || weeksOver || noPlan) {
    const top = ranked[0]!, np = noPlan ? ` ${noPlan} had no plan.` : "";
    const head = top.rs > 0 ? `${LEAK_VERB[top.kind]} cost ${inr(top.rs)} ${ph}, the most of four leaks; ` : `Nothing was lost to the four leaks ${ph}; `;
    return { ...base, word: "Leaking", tone: "amber", say: `${head}${off} of ${N} trades went off plan.${np}` };
  }
  return { ...base, word: "On plan", tone: "teal", say: N === 1 ? `The one trade ${ph} kept to its plan.` : `All ${N} trades ${ph} kept to their plans.` };
}
export const pastLine = (t: Trade, e: ExitM) => `${t.symbol} is ${e.k} session${e.k === 1 ? "" : "s"} past the exit price you wrote: ${inr(e.pending)} under it at the ${dShort(e.lastDate!)} close.`;

/** cumulative rupees of one leak by date over all history (TJ-RUN) */
export function runOf(a: Analysis, kind: LeakKind): { date: string; cum: number }[] {
  let c = 0; return a.leaks.filter((l) => l.kind === kind).map((l) => ({ date: l.date, cum: (c += l.rs) }));
}
/** the 13 weeks ending the week of asOf, oldest first */
export function weeks13(a: Analysis): Week[] {
  const end = mondayOf(a.asOf); const out: Week[] = [];
  for (let i = 12; i >= 0; i--) { const m = addDays(end, -7 * i); out.push(a.weeks.get(m) ?? { monday: m, count: 0, over: 0, overRs: 0, overMade: 0, busiest: null, busiestN: 0 }); }
  return out;
}
export { addDays };
