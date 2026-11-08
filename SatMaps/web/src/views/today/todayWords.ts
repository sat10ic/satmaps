// Pure helpers for the TODAY screen (UX overhaul brief 5, 8 Nov). No data fetching, no React.
import { PERIOD_WORDS, fmtPct, type Period } from "@/lib/todaySlice";

/* One minimum count for every share on TODAY (coherence addendum rule 3). Below it a share is neutral (hatched) and says "n too small". */
export const SHARE_MIN_N = 5;
export const isSmallShare = (n: number): boolean => n < SHARE_MIN_N;

/* The window in words: "today" for 1 day, "over 1 month" otherwise. */
export function windowPhrase(period: Period): string {
  return period === "1D" ? "today" : `over ${PERIOD_WORDS[period]}`;
}

/* "4 of 7 up today"; "1 of 3 up today · n too small" when n is under 5. */
export function shareWords(k: number, n: number, period: Period): string {
  if (n <= 0) return "no stocks measured";
  const base = `${k} of ${n} up ${windowPhrase(period)}`;
  return isSmallShare(n) ? `${base} · n too small` : base;
}

/* Hero copy uses the short theme name: "Telecom - Cellular & Fixed line services" -> "Telecom". The full name stays in the title. */
export const shortName = (name: string): string => (name.split(" - ")[0] ?? name).trim();

/* The one explainer line under the hero: three terms, each defined in plain words. */
export const EXPLAINER_TODAY = "Money-weighted: each stock counts by money traded, max 25%. Busier: 20%+ of stocks surging. Climbing: ranked higher than 3 months ago.";

export interface HeroLeader { name: string; tw: number | null; up: number; n: number }
/* Hero: the count of emerging themes, then the leading theme in the window. */
export function heroSentence(emerging: number, leader: HeroLeader | null, period: Period): { text: string; title: string } {
  const head = emerging > 0
    ? `${emerging} ${emerging === 1 ? "theme is" : "themes are"} busier than usual and climbing the ranks.`
    : "No theme is both busier than usual and climbing today.";
  if (!leader) return { text: head, title: head };
  const small = isSmallShare(leader.n) ? ", n too small" : "";
  const text = `${head} ${shortName(leader.name)} led ${windowPhrase(period)} (${fmtPct(leader.tw, 1)}, ${leader.up} of ${leader.n} up${small}).`;
  const title = `${leader.name} led ${windowPhrase(period)}: ${fmtPct(leader.tw, 2)} weighted by money traded; ${leader.up} of ${leader.n} stocks up.`;
  return { text, title };
}

/* Three facts on the one-line state row. */
export function netWords(net: number): string {
  if (net < 0) return `${-net} more fell than rose`;
  if (net > 0) return `${net} more rose than fell`;
  return "rises and falls level";
}

/* Theme river: money-weighted daily moves of the top themes over the last N sessions.
   Positive moves stack above the zero line, negative moves below; each band is one theme, in list order. */
export const RIVER_COLOURS = ["#1d1c18", "#b8532f", "#c9a227", "#5f7d6a", "#4f6d86", "#7b4f6e"];
export interface RiverTheme { name: string; seq: (number | null)[] }
export interface RiverBand { name: string; colour: string; upBase: number[]; up: number[]; dnBase: number[]; dn: number[]; last: number }
export interface RiverModel { bands: RiverBand[]; maxUp: number; maxDn: number; days: number; risen: number; of: number }
export function riverModel(themes: RiverTheme[], days = 20): RiverModel {
  const pick = (t: RiverTheme, i: number): number => {
    const x = t.seq[t.seq.length - days + i];
    return typeof x === "number" && Number.isFinite(x) ? x : 0;
  };
  const bands: RiverBand[] = themes.map((t, j) => ({ name: t.name, colour: RIVER_COLOURS[j % RIVER_COLOURS.length]!, upBase: [], up: [], dnBase: [], dn: [], last: pick(t, days - 1) }));
  let maxUp = 0, maxDn = 0;
  for (let i = 0; i < days; i++) {
    let pc = 0, nc = 0;
    themes.forEach((t, j) => {
      const v = pick(t, i);
      const b = bands[j]!;
      const p = Math.max(0, v), q = Math.max(0, -v);
      b.upBase.push(pc); pc += p; b.up.push(pc);
      b.dnBase.push(nc); nc += q; b.dn.push(nc);
    });
    maxUp = Math.max(maxUp, pc);
    maxDn = Math.max(maxDn, nc);
  }
  return { bands, maxUp, maxDn, days, risen: bands.filter((b) => b.last > 0).length, of: bands.length };
}

/* A top-5 row whose sub-scores read weak carries its reason in words (coherence addendum rule 5). */
export function reasonLabel(k: number, n: number, rank: number, win = "today"): string | null {
  if (rank > 5 || n <= 0 || isSmallShare(n)) return null;
  return k / n < 0.5 ? `ranked by return ${win}; only ${k} of ${n} up ${win}` : null;
}
