/* Concept 1 adapter (RADAR group constellation, MARKET compact): industry groups from today_slice.json, and each member's daily history from
   member_history.json (dates[], members {SYM: {d1, r5}}; d1 = % return vs the previous session, null where a close or bad-price rule drops the day).
   The member file is aligned to the group dates by its first date. A group frame compounds the last CON_WIN member days; a null day drops that member. */
import { useMemo } from "react";
import { useJsonOnce } from "@/components/viz/dataOnce";
import { comp, dlabel, isNum } from "./conceptLayout";

export const CON_WIN = 5; /* sessions in one group frame: momentum = compounded median move, breadth = mean share of members up */

export interface TodayGroupIn {
  name: string; sector?: string | null; count: number; state?: string | null; vsMarket1M?: number | null;
  win?: Record<string, { median?: number | null; upPct?: number | null; spread?: number | null } | undefined>;
  members: string[]; seq20?: [string, number | null][]; up20?: [string, number | null, number | null][];
}
export interface TodayRowIn { s: string; ind?: string | null; ret?: Record<string, number | null> | null; rs63Pctile?: number | null; adtvCr?: number | null }
export interface TodayIn { session?: string; groups?: { industry?: TodayGroupIn[] }; rows?: TodayRowIn[] }
export interface MemberHistoryIn { dates?: string[]; members?: Record<string, { d1?: (number | null)[]; r5?: (number | null)[] } | undefined> }

export interface CGroup {
  name: string; sector: string | null; n: number; state: string | null; vsMkt1M: number | null;
  med: [string, number | null][]; up: [string, number | null][];
  w1D: { median: number | null; upPct: number | null; spread: number | null }; w5D: { median: number | null; upPct: number | null; spread: number | null }; w1M: { median: number | null; upPct: number | null; spread: number | null };
  members: string[];
}
export interface CMember { s: string; r1: number | null; r5: number | null; r1m: number | null; rs: number | null; adtv: number | null; ind: string | null; seq: (number | null)[] }
export interface Constellation {
  session: string | null; dates: string[]; groups: CGroup[]; members: Record<string, CMember>;
  /* index in `dates` of the first session that member history covers */
  memberOffset: number; memberSessions: number;
  /* the calm-state words the view prints: what is missing and which file it comes from */
  missing: string[];
}

const pick = (w: TodayGroupIn["win"], k: string) => {
  const x = w?.[k];
  return { median: x?.median ?? null, upPct: x?.upPct ?? null, spread: x?.spread ?? null };
};

export function buildConstellation(t: TodayIn, mh: MemberHistoryIn | null = null): Constellation {
  const rows = new Map((t.rows ?? []).map((r) => [r.s, r]));
  const src = (t.groups?.industry ?? []).filter((g) => Array.isArray(g.seq20) && g.seq20.length > 0 && Array.isArray(g.up20) && g.up20.length > 0);
  const dates = src.length ? src[0]!.seq20!.map((d) => d[0]) : [];
  const groups: CGroup[] = src.map((g) => ({
    name: g.name, sector: g.sector ?? null, n: g.count, state: g.state ?? null, vsMkt1M: g.vsMarket1M ?? null,
    med: g.seq20!.map(([d, v]) => [d, v] as [string, number | null]),
    up: g.up20!.map(([d, u]) => [d, u] as [string, number | null]),
    w1D: pick(g.win, "1D"), w5D: pick(g.win, "5D"), w1M: pick(g.win, "1M"),
    members: g.members ?? [],
  }));
  const used = new Set(groups.flatMap((g) => g.members));
  const mDates = mh?.dates ?? [];
  const memberSessions = mDates.length;
  const first = mDates.length ? dates.indexOf(mDates[0]!) : -1;
  const memberOffset = mDates.length ? (first >= 0 ? first : Math.max(0, dates.length - mDates.length)) : dates.length;
  const members: Record<string, CMember> = {};
  for (const s of used) {
    const x = rows.get(s);
    const hist = mh?.members?.[s];
    if (!x && !hist) continue;
    members[s] = {
      s, r1: x?.ret?.["1D"] ?? null, r5: x?.ret?.["5D"] ?? null, r1m: x?.ret?.["1M"] ?? null, rs: x?.rs63Pctile ?? null, adtv: x?.adtvCr ?? null, ind: x?.ind ?? null,
      seq: (hist?.d1 ?? []).map((v) => (isNum(v) ? v : null)),
    };
  }
  const missing: string[] = [];
  const firstDot = memberOffset + CON_WIN - 1;
  if (!mh) {
    missing.push("member history: not loaded (member_history.json); no member dots");
  } else if (memberSessions < dates.length) {
    missing.push(`member history: ${memberSessions} of ${dates.length} sessions (member_history.json); member dots start ${dlabel(dates[firstDot])}`);
  }
  const noVs = groups.filter((g) => g.vsMkt1M == null).length;
  if (noVs) missing.push(`vs-market 1M missing for ${noVs} groups (groups[].vsMarket1M)`);
  return { session: t.session ?? null, dates, groups, members, memberOffset, memberSessions, missing };
}

/* group frame e (session index) over the window [e-CON_WIN+1, e]: x = compounded median move, y = mean share of members up. Null before the window fills. */
export function groupFrames(g: CGroup, T: number): { x: (number | null)[]; y: (number | null)[] } {
  const x: (number | null)[] = [], y: (number | null)[] = [];
  for (let e = 0; e < T; e++) {
    if (e < CON_WIN - 1) { x.push(null); y.push(null); continue; }
    const w = g.med.slice(e - CON_WIN + 1, e + 1).map((d) => d[1]);
    x.push(comp(w));
    const u = g.up.slice(e - CON_WIN + 1, e + 1).map((d) => d[1]);
    y.push(u.every(isNum) ? (u as number[]).reduce((a, b) => a + b, 0) / CON_WIN : null);
  }
  return { x, y };
}

/* members of a group at frame e: their 5-session compounded return and share of up days, only where member history covers the whole window */
export interface MemberFrame { s: string; ret: number; up: number; m: CMember }
export function memberFrame(c: Constellation, g: CGroup, e: number): MemberFrame[] {
  const out: MemberFrame[] = [];
  for (const s of g.members) {
    const m = c.members[s];
    if (!m || m.seq.length < CON_WIN) continue;
    const from = e - CON_WIN + 1 - c.memberOffset, to = e - c.memberOffset;
    if (from < 0 || to >= m.seq.length) continue;
    const w = m.seq.slice(from, to + 1);
    const ret = comp(w);
    if (ret == null) continue;
    out.push({ s, ret, up: (100 * w.filter((v) => (v as number) > 0).length) / CON_WIN, m });
  }
  return out;
}

export function firstDotFrame(c: Constellation): number {
  return c.memberOffset + CON_WIN - 1;
}

export function useConstellation(): { model: Constellation | null; err: string | null } {
  const tod = useJsonOnce<TodayIn>("/data/today_slice.json");
  /* fable: nightly member history on purpose: the group lines come from today_slice.json (nightly, turnover-weighted seq20), so the member
     dots stay on the same nightly day; the fresh copy (lib/freshData) cannot extend the lines without recomputing a different measure */
  const mh = useJsonOnce<MemberHistoryIn>("/data/member_history.json", true);
  const ready = !!tod.data && (!!mh.data || !!mh.err);
  const model = useMemo(() => (ready && tod.data ? buildConstellation(tod.data, mh.data ?? null) : null), [ready, tod.data, mh.data]);
  return { model, err: tod.err ?? null };
}
