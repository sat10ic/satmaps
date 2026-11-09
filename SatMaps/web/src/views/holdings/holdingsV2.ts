/* HOLDINGS v2 (overhaul v2 grammar pass, 9 Nov 2026): pure data functions, no React. Brief: design/ux_overhaul/briefs/V2_HOLDINGS_2026-11.md.
   Display only: every verdict, level and quantity is read from positions_copilot.json (web/tools/copilot.py decide()) or exit_versions.json; nothing is re-decided here. */

export interface ExitPolicy { primary?: string; hover?: string; router_state?: string; version?: string }
export interface Reason { rule?: string; text?: string }
export interface Position {
  symbol?: string; s?: string; qty?: number; avg_price?: number; entry_date?: string | null; planned_stop?: number | null; setup?: string | null; status?: string; reason?: string;
  trade?: { close?: number; ret_pct?: number | null; pnl_rs?: number | null; r_now?: number | null; mae_r?: number | null; mfe_r?: number | null; days_held?: number | null; give_back_frac?: number | null };
  levels?: { trading_stop?: number | null; R_per_share?: number | null; catastrophic?: { level?: number; rule?: string; r_at_level?: number | null; from_close_pct?: number | null } | null; sma50?: number | null };
  damage?: { label?: string | null };
  decision?: { state?: string | null; action?: string | null; qty_action?: number | null; headline?: string; reasons?: Reason[]; exit_policy?: ExitPolicy; hold_through?: { catastrophic_stop?: number; expiry_rule?: string; max_loss_from_here_rs?: number } | null };
  exit_policy?: ExitPolicy; size?: unknown; entry_state?: string;
}
export interface PnlRow { pnl_rs?: number; pct?: number; limit_pct?: number; hit?: boolean; used_fraction?: number }
export interface PosFile {
  asof?: string; status?: string; positions?: Position[]; exitedWatch?: unknown[]; alerts?: unknown[];
  sources?: { manual?: { status?: string; message?: string; n?: number }; dhan?: { status?: string; message?: string; n?: number } };
  market?: { regime?: { label?: string } };
  limits?: {
    capital?: number; profile?: string; state?: string; reason?: string; status?: string;
    pnl?: { day?: PnlRow; week?: PnlRow; month?: PnlRow; account?: PnlRow & { drawdown_pct?: number } };
    capacity?: { open_positions?: number; max_positions?: number; slots_free?: number; open_risk_rs?: number; open_risk_pct?: number; heat_limit_pct?: number; heat_ok?: boolean; risk_per_trade_pct?: number; risk_per_trade_rs?: number };
  };
  guardrails?: {
    trade_caps?: { today?: { count?: number; cap?: number; hit?: boolean }; week?: { count?: number; cap?: number; hit?: boolean }; entries_left_next_session?: number; next_session?: string };
    cooldown?: { cooldown_sessions?: number; active?: unknown[] }; exit_nags?: unknown[]; no_stop?: unknown[]; nags?: unknown[];
  };
  summary?: { n?: number; exitToday?: string[]; message?: string };
}

export const symOf = (p: Position): string => p.symbol ?? p.s ?? "?";
/** v1 read positions[].exit_policy; the producer nests it under decision (copilot.py decide()). Read both. */
export const policyOf = (p: Position): ExitPolicy | null => p.exit_policy ?? p.decision?.exit_policy ?? null;

export type Kind = "exit" | "trim" | "buy" | "check" | "hold";
export const KIND_ORDER: Record<Kind, number> = { exit: 0, trim: 1, buy: 2, check: 3, hold: 4 };
/** Plain verdict word for decide()'s state + action. Never softens: every EXIT-family state reads as exit. */
export function verdictOf(state: string | null | undefined, action: string | null | undefined): { word: string; kind: Kind } {
  switch (state) {
    case "EXIT": return { word: "Exit at the open", kind: "exit" };
    case "EXIT_BEFORE": return { word: "Exit before results", kind: "exit" };
    case "UNSELLABLE": return { word: "Locked: sell when it trades", kind: "exit" };
    case "TRIM_HALF_RECLAIM_WATCH": return action === "HOLD_TRIMMED" ? { word: "Trimmed: hold the rest", kind: "trim" } : { word: "Trim half", kind: "trim" };
    case "TAKE_PROFIT": return action === "SELL_ALL" ? { word: "Take profit: sell all", kind: "trim" } : { word: "Take profit: sell part", kind: "trim" };
    case "RE_ENTER": return { word: "Buy back the trimmed part", kind: "buy" };
    case "HOLD_WATCH": return { word: "Hold, watch closely", kind: "hold" };
    case "HOLD": return { word: "Hold", kind: "hold" };
    default: return { word: "Check by hand", kind: "check" };
  }
}
/** The order line for Copy order. Null when decide() asks for no quantity (owner decision: no order routing, the button only copies). */
export function orderText(p: Position): string | null {
  const a = p.decision?.action, q = p.decision?.qty_action;
  if (q == null || !(q > 0)) return null;
  const side = a === "SELL_ALL" || a === "SELL_HALF" || a === "SELL_TRANCHE" ? "SELL" : a === "ADD_BACK" ? "BUY" : null;
  return side ? `${side} ${q} ${symOf(p)} NSE at the open` : null;
}
export const DAMAGE_WORDS: Record<string, string> = { BETA_FLUSH: "fell with the market", RETAIL_SHAKEOUT: "small holders shaken out", DISTRIBUTION: "big players selling", MIXED: "mixed cause" };
export const damageWords = (label: string | null | undefined): string => DAMAGE_WORDS[label ?? ""] ?? "no fall to explain";

/* ---------- exit leg from exit_versions.json ---------- */
export interface Leg { state: "CHOPPY" | "EXPANDING"; firstR: number | null; firstWord: string | null; frac: number | null; beR: number | null; beAfterFirst: boolean; trail: string | null; trims: string[]; close: string | null; label: string | null }
const PARTIAL_R: Record<string, number> = { R1_OR_SUPPLY: 1, R1_OR_5PCT: 1, R2: 2 };
const PARTIAL_LABEL: Record<string, string> = { R1_OR_SUPPLY: "+1R or first supply", R1_OR_5PCT: "+1R or +5%", R2: "+2R" };
export function legOf(vx: unknown, version: string | null | undefined, state: string | null | undefined): Leg | null {
  if (state !== "CHOPPY" && state !== "EXPANDING") return null;
  const v = (vx as Record<string, unknown> | null)?.[version ?? "poly_default"] as Record<string, unknown> | undefined;
  const l = v?.[state] as { partial?: string | null; frac?: number; be?: string | number | null; trail?: string | null; trims?: string[] } | undefined;
  if (!v || !l) return null;
  const partial = l.partial ?? null;
  return {
    state, firstR: partial ? PARTIAL_R[partial] ?? null : null, firstWord: partial ? PARTIAL_LABEL[partial] ?? partial : null, frac: typeof l.frac === "number" ? l.frac : null,
    beR: typeof l.be === "number" ? l.be : null, beAfterFirst: l.be === "AFTER_PARTIAL", trail: l.trail ?? null, trims: l.trims ?? [], close: typeof v.close_rule === "string" ? v.close_rule : null,
    label: typeof v.label === "string" ? v.label : null,
  };
}
export const fracWord = (f: number | null): string => (f == null ? "part" : Math.abs(f - 1 / 3) < 0.01 ? "1/3" : Math.abs(f - 0.5) < 0.01 ? "half" : `${Math.round(f * 100)}%`);

/* ---------- one track per holding, shared R scale ---------- */
export interface Track { sym: string; now: number | null; best: number | null; cat: number | null; stop: number | null; first: number | null; be: number | null; stopPctBelow: number | null }
export function trackOf(p: Position, leg: Leg | null): Track {
  const R = p.levels?.R_per_share ?? null, close = p.trade?.close ?? null, stopPx = p.levels?.trading_stop ?? null;
  const fin = (x: number | null | undefined) => (typeof x === "number" && Number.isFinite(x) ? x : null);
  return {
    sym: symOf(p), now: fin(p.trade?.r_now), best: fin(p.trade?.mfe_r), cat: fin(p.levels?.catastrophic?.r_at_level), stop: R ? -1 : null,
    first: leg?.firstR ?? null, be: leg?.beR ?? null,
    stopPctBelow: stopPx != null && close ? Math.round(((close - stopPx) / close) * 1000) / 10 : null,
  };
}
export function scaleOf(ts: Track[]): [number, number] {
  const xs = ts.flatMap((t) => [t.now, t.best, t.cat, t.stop, t.first, t.be]).filter((x): x is number => x != null);
  const lo = Math.max(-5, Math.min(-1.5, ...xs) - 0.25), hi = Math.min(8, Math.max(2.5, ...xs) + 0.25);
  return [lo, hi];
}
export const sortPositions = (ps: Position[]): Position[] =>
  [...ps].sort((a, b) => KIND_ORDER[verdictOf(a.decision?.state, a.decision?.action).kind] - KIND_ORDER[verdictOf(b.decision?.state, b.decision?.action).kind] || symOf(a).localeCompare(symOf(b)));

/* ---------- hero sentence ---------- */
export function heroSentence(ps: Position[]): string {
  if (!ps.length) return "Nothing to sell at the open: you hold nothing on file.";
  const k = ps.map((p) => verdictOf(p.decision?.state, p.decision?.action).kind);
  const ex = k.filter((x) => x === "exit").length, tr = k.filter((x) => x === "trim").length, bb = k.filter((x) => x === "buy").length, ck = k.filter((x) => x === "check").length;
  const parts = [ex ? `${ex} to exit` : null, tr ? `${tr} to trim` : null, bb ? `${bb} to buy back` : null, ck ? `${ck} to check by hand` : null].filter(Boolean);
  return `${ps.length} held: ${parts.length ? parts.join(", ") : "hold all"} at the open.`;
}

/* ---------- account room ---------- */
export interface LimitBar { key: string; label: string; pct: number; limit: number; hit: boolean }
export function limitBars(l: PosFile["limits"]): LimitBar[] {
  const p = l?.pnl; if (!p) return [];
  const rows: [string, string, PnlRow | undefined][] = [["day", "today", p.day], ["week", "this week", p.week], ["month", "this month", p.month], ["account", "from peak", p.account]];
  return rows.filter(([, , r]) => r && typeof r.limit_pct === "number").map(([key, label, r]) => ({ key, label, pct: typeof (r as { drawdown_pct?: number }).drawdown_pct === "number" ? (r as { drawdown_pct: number }).drawdown_pct : r!.pct ?? 0, limit: r!.limit_pct!, hit: !!r!.hit }));
}
export const roomWord = (l: PosFile["limits"]): string => (!l?.state ? "Account limits not read" : l.state === "OK" ? "Room to trade: loss limits clear" : `Account ${l.state.toLowerCase()}: ${l.reason ?? "see the limits"}`);

/* ---------- add-holdings sources ---------- */
export interface Source { id: string; name: string; where: string; status: string; on: boolean; hover: string }
export function sourcesOf(f: PosFile | null): Source[] {
  const m = f?.sources?.manual, d = f?.sources?.dhan;
  const st = (s: string | undefined) => (s ? s.toLowerCase().replace(/_/g, " ") : "not read");
  return [
    { id: "manual", name: "Type them in", where: "positions.json", status: st(m?.status), on: m?.status === "OK" || (m?.n ?? 0) > 0, hover: m?.message ?? "manual source not read" },
    { id: "zerodha", name: "Zerodha holdings CSV", where: "fills the same file", status: "import", on: false, hover: "python web/tools/positions.py --import-zerodha <holdings.csv> fills symbol, qty and average price into positions.json (positions_copilot.json summary.message)." },
    { id: "dhan", name: "Dhan login", where: "broker feed", status: st(d?.status), on: d?.status === "OK" || (d?.n ?? 0) > 0, hover: d?.message ?? "Dhan source not read" },
  ];
}
