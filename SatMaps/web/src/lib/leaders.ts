/* Leaders & Setups data (web/tools/build_leaders.py -> /data/leaders.json, /data/leaders_series/<SYM>.json).
   Items #2 leaders of leaders, #3 trend template, #5 RS line new high before price, #7 VCP / tight closes, #8 momentum burst. */
import { useEffect, useState } from "react";

export type TTCheck = [string, boolean | null];
export interface Vcp { depths: number[]; n: number; contracting: boolean; pivot: number; dist: number; dry: number | null; tightN: number; tightTol: number; tight: boolean; ready: boolean; baseDays: number | null }
export interface Burst { kind: "4%" | "3 days"; d: string; ago: number; ch: number; dcr: number; vx: number; quiet: boolean }
export interface LStock { tt: TTCheck[]; tp: number; tn: number; fromHi: number; fromLo: number; rsNh: boolean; rsBefore: boolean; rsNhDay: string | null; rsChg20: number | null; vcp: Vcp | null; mb: Burst | null; cp10: number; cp20: number; cpw20: number }
export interface LRow { s: string; th: string; rs: number | null; fromHi: number; v: string; tp: number; tn: number; cp20: number; liq: number }
export interface LolRow extends LRow { grp: string; ready: string; inTheme: number }
export interface RsRow extends LRow { day: string; chg: number | null }
export interface ReadyRow extends LRow { depths: number[]; pivot: number; dist: number; dry: number | null; tightN: number; contracting: boolean }
export interface MbRow extends LRow { kind: string; d: string; ago: number; ch: number; dcr: number; vx: number; quiet: boolean; cp10: number }
export interface GroupTT { pct: number | null; n: number; names: string[] }
export interface Leaders {
  session: string; rules: Record<string, number>; counts: Record<string, number>;
  market: { series: [string, number | null, number][]; universe: number; note: string };
  stocks: Record<string, LStock>; themes: Record<string, GroupTT>; industries: Record<string, GroupTT>; topGroups: string[];
  lists: { lol: LolRow[]; rsnh: RsRow[]; ready: ReadyRow[]; mb: MbRow[] };
}
export interface RsSeries { d: string[]; rs: (number | null)[]; nh: string[]; pnh: string[] }

let cache: Promise<Leaders> | null = null;
export function useLeaders(): Leaders | null {
  const [d, setD] = useState<Leaders | null>(null);
  useEffect(() => { cache ??= fetch("/data/leaders.json").then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json(); }); cache.then(setD).catch(() => setD(null)); }, []);
  return d;
}
export function useRsSeries(sym: string): RsSeries | null | "none" {
  const [s, setS] = useState<RsSeries | null | "none">(null);
  useEffect(() => { setS(null); fetch(`/data/leaders_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); }).then(setS).catch(() => setS("none")); }, [sym]);
  return s;
}
/* "8/8" or "6/6 (2 n/a)" for young stocks */
export const ttLabel = (x: LStock) => (x.tn ? `${x.tp}/${8 - x.tn}` : `${x.tp}/8`);
export const ttTip = (x: LStock) => `Trend template: ${x.tp} of 8 checks pass` + (x.tn ? ` (${x.tn} can't be checked yet: under 200-250 sessions of history)` : "") + ". " + x.tt.map(([k, ok]) => `${ok === null ? "–" : ok ? "✓" : "✗"} ${k}`).join(" · ");
export const baseText = (v: Vcp) => v.depths.map((d) => `${Math.round(d)}%`).join(" → ");
export const HELP = {
  tt: "What does this mean? Mark Minervini's trend template: 8 checks that a stock is in a healthy uptrend (price above its 50/150/200-day averages, the averages stacked and rising, 30%+ off the 52-week low, within 25% of the high, RS rank 70+). It is a filter, not a buy signal: leaders come from the 8/8 group.",
  lol: "What does this mean? The few stocks that pass every trend check (8/8), are in the top 10% for 3-month strength (RS 90+), are one of the 3 strongest names in a theme that ranks top-20 or is climbing fastest, sit within 15% of the 52-week high and trade ₹5 Cr+ a day. Studies: stocks near their 52-week high in strong industries keep leading.",
  rsnh: "What does this mean? The RS line is the stock divided by the Nifty 500. When it makes a new high in the last 10 days while the price has not, the stock is quietly beating the market - often the first sign of a true leader, especially during a pullback.",
  ready: "What does this mean? A base where each pullback is smaller than the last (for example 18% → 9% → 4%), volume drying up (last 10 days under 85% of the 50 before) or 3+ closes inside a tight band, the last pullback no deeper than 2.5 normal days, and the price within 1.25 normal days (ADR) of the pivot (the high of the last pullback). Buyers absorb supply; the breakout comes through the pivot.",
  mb: "What does this mean? Stockbee's momentum burst, sized for NSE: an up day of at least 4% and at least one normal day (ADR) on more volume than the day before, after a quiet day and a calm week, closing in the top 40% of its range - or at least 10% and 2.5 normal days in 3 straight up days. A flag only: listed only for trend-template 6/8+ names with Rs 25 Cr+ a day or RS 90+ (on its own a burst had no edge on NSE, 2016-2026). Bursts tend to run 3 to 5 days. Constructive share = days in the last 10 that closed well or pulled back quietly.",
};
