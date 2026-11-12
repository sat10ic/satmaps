import { SectorLead } from "./SectorLead";
import { twAvg } from "@/lib/groupStats";
import { useStructure, flowFired } from "@/lib/chips";
import { formatBreadthPrint } from "@/lib/finetune";
import { useReadings, TailwindBar } from "@/components/readings/Readings";
import { useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { PERIODS, fmtPct, tone, type Period, type Row, type Slice, type Group } from "@/lib/todaySlice";
import { useEdge, EdgeStockDrawer, EdgeThemeDrawer, VerdictStamp, PHASES, WARN_WORDS, DIV_WORDS, type EdgeData, type PhaseInfo } from "../today/edge/EdgeDrawer";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "./map.css";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { useMonitor } from "../market/MarketLine";
import { Masthead } from "@/components/nav/MastNav";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { Tv } from "@/theme/theme";
import { ChartCard } from "@/components/lieflat/core";
import { F13NestedTreemap, type TmBlock } from "@/components/lieflat/F13NestedTreemap";
import { F12DumbbellQueue } from "@/components/lieflat/F12DumbbellQueue";
import { HoverTerm } from "@/components/HoverTerm";
import { usePeDoc } from "@/components/pe/PeEngine";
import { mapEdgeWord, MAP_REACTOR_CHIPS, MAP_V2_EXPLAIN, mapEdgeStatus, moodVerdictWord } from "@/lib/plain";
import { windowPhrase } from "../today/todayWords";
import { MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { Band, Block, Above50, SectorHeat, IndustrySlope, PhaseShiftBlock, type Strip, type MoodCal, type MState } from "./MapV2Blocks";
import { edgeCounts, industrySlopes, phaseShift, sectorStrips, mapHeroWords, fitBand } from "./mapV2Data";
import { RotationMap } from "./RotationMap";
import { SectorPanels } from "./SectorLead";
import "../tonight/tonight-v2.css";
import "./map-v2.css";
import { MapClean, type CleanBlock } from "./MapClean";

/* MAP v2 (overhaul v2 grammar pass, 8 Nov 2026; brief design/ux_overhaul/briefs/V2_MAP_2026-11.md).
   One question: where did today's money go, which groups are leading or losing, and is that new or continuing?
   Band (two-tier mood + ribbon) → hero sentence + status → 1 treemap (area = money a day, colour = return) | 2 sector heat strip vs the Nifty 500 |
   3 industry rank slope | 4 phase shift this week → closed drawers holding the v1 rail panels and the value table.
   Colour by / group / filters live in one popover. At 390 the treemap is drawn at phone width with sector tiles only (never scaled). */
const W0 = 1120, H0 = 540;
const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const SPAN: Record<Period, number> = { "1D": 3, "3D": 5, "5D": 6, "7D": 7, "14D": 9, "1M": 12, "3M": 20, "6M": 30 };
export type ColourBy = "ret" | "rel" | "phase" | "rank" | "reactor" | "edge" | "flow";
const COLOURS: [ColourBy, string][] = [["ret", "Return"], ["rel", "vs Nifty 500"], ["phase", "Phase"], ["rank", "Rank change"], ["reactor", "Volume surge"], ["edge", "Edge"], ["flow", "Flow"]];
const LIQ: [number, string][] = [[0, "any size"], [0.5, "≥ ₹0.5 Cr/day"], [2, "≥ ₹2 Cr/day"], [10, "≥ ₹10 Cr/day"]];
const mix = (c: string, p: number, w: string) => `color-mix(in srgb, ${c} ${p}%, ${w})`;
const RAMP = [mix(Tv.down, 80, "black"), Tv.down, mix(Tv.down, 55, Tv.card), mix(Tv.down, 25, Tv.card), Tv.sunken, mix(Tv.up, 25, Tv.card), mix(Tv.up, 55, Tv.card), Tv.up, mix(Tv.up, 80, "black")];
const BLUE = Tv.skyInk;
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
/* colour-blind rule: every labelled tile carries a glyph with the sign, so red / green is never the only cue */
const signGlyph = (t: { val: number | null; ret: Record<string, number | null> }) => (t.val == null ? "" : t.val > 0 ? "▲ " : t.val < 0 ? "▼ " : "");
const unmapped = (s: string | null | undefined) => !s || s.startsWith("(") || s.includes("unmapped") || s.includes("lookup failed");
const cr = (v: number | null | undefined) => (v == null ? "—" : v >= 1000 ? `₹${(v / 1000).toFixed(1)}k Cr` : v >= 10 ? `₹${v.toFixed(0)} Cr` : `₹${v.toFixed(1)} Cr`);

function rampColour(v: number | null | undefined, span: number) {
  if (v == null) return Tv.g2;
  const t = Math.max(-1, Math.min(1, v / span)); return RAMP[Math.round((t + 1) * 4)]!;
}
function surgeColour(v: number | null | undefined) {
  if (v == null) return Tv.g2; if (v >= 40) return BLUE; if (v >= 20) return Tv.sky; if (v > 0) return Tv.skyTint; return Tv.sunken;
}
const twRet = (rows: Row[], p: string) => twAvg(rows.map((r) => [r.ret[p as keyof typeof r.ret], r.adtvCr] as [number | null, number | null]));
const surgeOf = (rows: Row[]) => (rows.length ? Math.round((100 * rows.filter((r) => r.reactorSurge).length) / rows.length) : null);
const topOf = (rows: Row[]) => { const t = [...rows].filter((r) => r.reactor != null).sort((a, b) => (b.reactor ?? 0) - (a.reactor ?? 0))[0]; return t ? `${t.s} ${t.reactor!.toFixed(1)}` : undefined; };
function reactorColour(v: number | null | undefined) {
  if (v == null) return Tv.g2; if (v >= 5) return BLUE; if (v >= 4) return Tv.sky; if (v >= 3.15) return Tv.skyTint; return Tv.sunken;
}
const EDGE_FILL: Record<string, string> = { EDGE: Tv.up, WAIT: BLUE, WATCH: Tv.skyTint, NARROW: Tv.skyTint, CHECK: Tv.amber, THIN: Tv.sunken, "NO EDGE": Tv.sunken };
const EDGE_LEGEND = ["EDGE", "WAIT", "WATCH", "CHECK", "NO EDGE", "THIN"] as const;

/* Squarified treemap (Bruls et al.), no dependency: items with value > 0 laid out in rect. */
export type Rect = { x: number; y: number; w: number; h: number };
export function squarify<T extends { v: number }>(items: T[], r: { x: number; y: number; w: number; h: number }): (T & { x: number; y: number; w: number; h: number })[] {
  const out: (T & Rect)[] = []; const tot = items.reduce((a, b) => a + b.v, 0); if (!tot || r.w <= 0 || r.h <= 0) return out;
  const scale = (r.w * r.h) / tot; let rest = [...items].sort((a, b) => b.v - a.v); let { x, y, w, h } = r;
  const worst = (row: number[], side: number) => { const s = row.reduce((a, b) => a + b, 0); const mx = Math.max(...row), mn = Math.min(...row); return Math.max((side * side * mx) / (s * s), (s * s) / (side * side * mn)); };
  while (rest.length) {
    const side = Math.min(w, h); const row: T[] = [rest[0]!]; let i = 1;
    while (i < rest.length && worst([...row, rest[i]!].map((d) => d.v * scale), side) <= worst(row.map((d) => d.v * scale), side)) { row.push(rest[i]!); i++; }
    rest = rest.slice(i); const s = row.reduce((a, b) => a + b.v * scale, 0);
    if (w >= h) { const cw = s / h; let yy = y; for (const d of row) { const hh = (d.v * scale) / cw; out.push({ ...d, x, y: yy, w: cw, h: hh }); yy += hh; } x += cw; w -= cw; }
    else { const ch = s / w; let xx = x; for (const d of row) { const ww = (d.v * scale) / ch; out.push({ ...d, x: xx, y, w: ww, h: ch }); xx += ww; } y += ch; h -= ch; }
  }
  return out;
}
/* Every tile must be clickable: items whose share would draw smaller than MIN_W x MIN_H are folded into one "+N more" tile. */
const MIN_W = 46, MIN_H = 30;
export type Item = { key: string; label: string; v: number; kind: "sector" | "industry" | "sub" | "stock" | "more"; ind?: string; pi?: PhaseInfo; val: number | null; ret: Record<string, number | null>; verdict?: string; reactor?: number | null; surge?: number | null; top?: string; parent?: string; members?: Item[]; n?: number };
function foldSmall(items: Item[], r: Rect): Item[] {
  const s = [...items].sort((a, b) => b.v - a.v), tot = s.reduce((a, b) => a + b.v, 0), area = r.w * r.h; const keep: Item[] = []; let rest: Item[] = [];
  for (let i = 0; i < s.length; i++) { if (rest.length || (s[i]!.v / tot) * area < MIN_W * MIN_H * 1.6) rest = s.slice(i); else { keep.push(s[i]!); continue; } break; }
  if (rest.length === 1 && keep.length) keep.push(rest[0]!); else if (rest.length) {
    const v = rest.reduce((a, b) => a + b.v, 0); keep.push({ key: "more:" + rest.map((x) => x.key).join("|").slice(0, 60), label: `+${rest.length} more`, v: Math.max(v, (tot * MIN_W * MIN_H * 2.2) / area), kind: "more", val: null, ret: {}, members: rest, n: rest.length });
  }
  return keep;
}

/* Lay out, then keep folding the smallest drawn tile into "+N more" until every tile is at least MIN_W x MIN_H (so every tile can be clicked). */
function layoutFolded(items: Item[], r: Rect): (Item & Rect)[] {
  let cur = foldSmall(items, r);
  for (let k = 0; k < 60; k++) {
    const L = squarify(cur, r); const bad = L.filter((t) => t.w < MIN_W || t.h < MIN_H);
    if (!bad.length || L.length <= 1) return L;
    const real = cur.filter((x) => x.kind !== "more").sort((a, b) => a.v - b.v); const more = cur.find((x) => x.kind === "more");
    if (!real.length) return L;
    const take = real[0]!; const members = [...(more?.members ?? []), take]; const tot = items.reduce((a, b) => a + b.v, 0);
    const rest = cur.filter((x) => x !== take && x !== more); if (rest.length === 0) return squarify(items.length ? [items[0]!] : [], r);
    cur = [...rest, { key: "more:" + members.map((x) => x.key).join("|").slice(0, 60), label: `+${members.length} more`, v: Math.max(members.reduce((a, b) => a + b.v, 0), (tot * MIN_W * MIN_H * 2.6) / (r.w * r.h)), kind: "more", val: null, ret: {}, members, n: members.length }];
  }
  return squarify(cur, r);
}
export type GroupBy = "sector" | "industry" | "sub";
export type Level = { kind: "all" } | { kind: "sector"; name: string } | { kind: "industry"; name: string; sector: string } | { kind: "sub"; name: string; ind: string; sector: string } | { kind: "more"; title: string; items: Item[] };
type Panel = { kind: "industry"; name: string } | { kind: "theme"; name: string } | { kind: "stock"; sym: string } | null;

export function MapScreen({ onNav }: { onNav: (tab: string) => void }) {
  const STRUCT = useStructure();
  const [slice, setSlice] = useState<Slice | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [period, setPeriod] = useState<Period>("1D");
  const [colour, setColour] = useState<ColourBy>("ret");
  const [rankWin, setRankWin] = useState<"5D" | "20D">("5D");
  const [stack, setStack] = useState<Level[]>([{ kind: "all" }]);
  const [groupBy, setGroupBy] = useState<GroupBy>("sector");
  const RD = useReadings();
  const [slopeOf, setSlopeOf] = useState<"industries" | "themes">("themes"); /* 9 Nov: the drawer is "Sub-industries climbing", so it opens on sub-industries (review FIX-5); industries stay one click away */
  const [theme, setTheme] = useState("");
  const [universe, setUniverse] = useState<"all" | "ipo">("all");
  const [liq, setLiq] = useState(0);
  const [liqMode, setLiqMode] = useState<"dim" | "hide">("dim");
  const [q, setQ] = useState("");
  const [panel, setPanel] = useState<Panel>(null);
  const [hover, setHover] = useState<{ it: Item; x: number; y: number } | null>(null);
  const edge = useEdge();
  const small = useSmall();
  const colRef = useRef<HTMLDivElement>(null);
  const [dim, setDim] = useState({ W: W0, H: H0 });
  const ms = usePeDoc<MState>("market_state.json");
  const ds = usePeDoc<Strip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json");
  useEffect(() => { fetch("/data/today_slice.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setSlice).catch((e: unknown) => setErr(String(e))); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { if (panel) setPanel(null); else setStack((s) => (s.length > 1 ? s.slice(0, -1) : s)); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [panel]);
  /* The treemap is laid out at the column's own width (never scaled): 1600 → about 1000 × 590; 390 → phone width × 380 with sector tiles only. */
  useEffect(() => {
    const el = colRef.current; if (!el) return;
    const f = () => { const w = Math.max(280, Math.floor(el.clientWidth) - 4); const H = small ? 380 : 580; /* 9 Nov: 596 → 580 to make room for the hatch key line under the map (1000 px fit) */ setDim((d) => (d.W === w && d.H === H ? d : { W: w, H })); };
    f(); const ro = new ResizeObserver(f); ro.observe(el); return () => ro.disconnect();
  }, [slice, small]);
  const { W, H } = dim;
  const z = 1;

  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const subBy = useMemo(() => new Map((slice?.groups.theme ?? []).map((g) => [g.name, g])), [slice]);
  const indBy = useMemo(() => new Map((slice?.groups.industry ?? []).map((g) => [g.name, g])), [slice]);
  const themeMembers = useMemo(() => (theme && slice ? new Set(slice.groups.theme.find((t) => t.name === theme)?.members ?? []) : null), [theme, slice]);
  const MON = useMonitor(); const { regime: RGM } = useRegimeEngine(); /* B2: breadth = regime.breadthPct, one number on every screen */
  const LOOK: Record<Period, number> = { "1D": 1, "3D": 3, "5D": 5, "7D": 7, "14D": 14, "1M": 21, "3M": 63, "6M": 126 };
  const mkt = useMemo(() => {
    const o: Record<string, number | null> = {};
    const s = MON?.chart.n500;
    for (const p of PERIODS) {
      if (p === "1D" && MON?.table[0]?.n500r != null) { o[p] = MON.table[0].n500r; continue; }
      const n = LOOK[p]; const a = s && s.length > n ? s[s.length - 1 - n] : null; const b = s?.[s.length - 1];
      o[p] = a != null && b != null && a ? (b / a - 1) * 100 : null;
    }
    return o;
  }, [MON]);

  // Universe: mapped stocks with 20-day turnover; unmapped and no-turnover names are counted, never sized as 0.
  const uni = useMemo(() => {
    const rows = slice?.rows ?? []; const ok: Row[] = []; let unm = 0; const noT: string[] = []; let filtered = 0;
    for (const r of rows) {
      if (unmapped(r.ind) || unmapped(r.sector)) { unm++; continue; }
      if (r.adtvCr == null || r.adtvCr <= 0) { noT.push(r.s); continue; }
      if (themeMembers && !themeMembers.has(r.s)) { filtered++; continue; }
      if (universe === "ipo" && !((r.id?.ipoSess ?? 999) <= 252)) { filtered++; continue; }
      if (liq && liqMode === "hide" && r.adtvCr < liq) { filtered++; continue; }
      ok.push(r);
    }
    return { ok, unm, noT, filtered };
  }, [slice, themeMembers, universe, liq, liqMode]);

  const valOf = (ret: Record<string, number | null>, reactor: number | null | undefined, verdict: string | undefined, surge?: number | null): number | null =>
    colour === "ret" ? ret[period] ?? null : colour === "rel" ? (ret[period] != null && mkt[period] != null ? ret[period]! - mkt[period]! : null) : colour === "reactor" ? (surge !== undefined ? surge ?? null : reactor ?? null) : verdict ? 1 : null;
  const fill = (it: Item) => {
    if (it.kind === "more") return Tv.g2;
    if (colour === "edge") return it.verdict ? EDGE_FILL[it.verdict] ?? Tv.sunken : Tv.sunken;
    if (colour === "reactor") return it.kind === "stock" ? reactorColour(it.reactor) : surgeColour(it.surge);
    if (colour === "phase") return it.pi?.ph ? PHASES[it.pi.ph]!.fill : Tv.sunken;
    if (colour === "rank") return it.pi ? rampColour(rankWin === "5D" ? it.pi.rk5 : it.pi.rk20, Math.max(4, Math.round(it.pi.n * (rankWin === "5D" ? 0.12 : 0.25)))) : Tv.sunken;
    if (colour === "flow") return it.kind === "stock" && flowFired(STRUCT, it.key) === true ? Tv.text : Tv.sunken;
    return rampColour(it.val, SPAN[period]);
  };

  const stockItem = (r: Row): Item => { const ev = edge?.stocks[r.s]?.verdict[0]; return { key: r.s, label: r.s, v: r.adtvCr!, kind: "stock", ret: r.ret, reactor: r.reactor, verdict: ev, parent: r.ind, val: valOf(r.ret, r.reactor, ev) }; };
  const indItem = (name: string, rows: Row[]): Item => {
    const g = indBy.get(name); const ret: Record<string, number | null> = {};
    for (const p of PERIODS) ret[p] = themeMembers || universe !== "all" || (liq && liqMode === "hide") ? twRet(rows, p) : g?.win[p]?.tw ?? twRet(rows, p);
    const reactor = null, surge = surgeOf(rows), top = topOf(rows); const ev = edge?.industries[name]?.verdict[0];
    return { pi: edge?.phase?.industries[name], key: "ind:" + name, label: name, v: rows.reduce((a, r) => a + (r.adtvCr ?? 0), 0), kind: "industry", ret, reactor, surge, top, verdict: ev, parent: rows[0]?.sector, val: valOf(ret, reactor, ev, surge), n: rows.length };
  };
  const subItem = (name: string, rows: Row[]): Item => {
    const g = subBy.get(name); const ret: Record<string, number | null> = {};
    for (const p of PERIODS) ret[p] = themeMembers || universe !== "all" || (liq && liqMode === "hide") ? twRet(rows, p) : g?.win[p]?.tw ?? twRet(rows, p);
    const reactor = null, surge = surgeOf(rows), top = topOf(rows); const ev = edge?.themes[name]?.verdict[0];
    return { pi: edge?.phase?.themes[name], key: "sub:" + name, label: name, v: rows.reduce((a, r) => a + (r.adtvCr ?? 0), 0), kind: "sub", ret, reactor, surge, top, verdict: ev, parent: rows[0]?.ind, ind: rows[0]?.ind, val: valOf(ret, reactor, ev, surge), n: rows.length };
  };
  const bySub = (rows: Row[]) => { const m = new Map<string, Row[]>(); for (const r of rows) { const k = unmapped(r.sub) ? r.ind : r.sub; const a = m.get(k) ?? []; a.push(r); m.set(k, a); } return m; };
  const tree = useMemo(() => {
    const bySec = new Map<string, Map<string, Row[]>>();
    for (const r of uni.ok) { const s = bySec.get(r.sector) ?? new Map(); const i = s.get(r.ind) ?? []; i.push(r); s.set(r.ind, i); bySec.set(r.sector, s); }
    return [...bySec.entries()].map(([sec, inds]) => { const all = [...inds.values()].flat(); const ret: Record<string, number | null> = {}; for (const p of PERIODS) ret[p] = twRet(all, p);
      return { sec, inds, all, ret, v: all.reduce((a, r) => a + (r.adtvCr ?? 0), 0) }; }).sort((a, b) => b.v - a.v);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [uni]);

  const lvl = stack[stack.length - 1]!;

  // Items + layout for the current level.
  const view = useMemo(() => {
    type Block = { title: string; sub: string; ret: number | null; rect: Rect; thin?: boolean; tiles: (Item & Rect)[]; onHead?: () => void };
    const blocks: Block[] = []; const listAll: Item[] = [];
    const full = { x: 0, y: 22, w: W, h: H - 22 };
    if (lvl.kind === "all" && small) {
      /* 390: sector-level tiles only, drawn at phone width; a tap drills into the sector's industries */
      const its = tree.map((t): Item => ({ key: "sec:" + t.sec, label: t.sec, v: t.v, kind: "sector", ret: t.ret, pi: edge?.phase?.sectors[t.sec], val: valOf(t.ret, null, undefined, surgeOf(t.all)), surge: surgeOf(t.all), top: topOf(t.all), n: t.all.length })); listAll.push(...its);
      blocks.push({ title: "All sectors", sub: cr(tree.reduce((a, t) => a + t.v, 0)), ret: null, rect: { x: 0, y: 0, w: W, h: H }, tiles: layoutFolded(its, full) });
    } else if (lvl.kind === "all" && groupBy === "sector") {
      const secs = squarify(tree.map((t) => ({ ...t, v: t.v })), { x: 0, y: 0, w: W, h: H });
      for (const s of secs) { const inner = { x: s.x + 2, y: s.y + 22, w: s.w - 4, h: s.h - 24 }; const its = [...s.inds.entries()].map(([n, rows]) => indItem(n, rows)); listAll.push(...its);
        blocks.push({ title: s.sec, sub: cr(s.v), ret: s.ret[period] ?? null, rect: { x: s.x, y: s.y, w: s.w, h: s.h }, tiles: inner.h > 8 && inner.w > 8 ? layoutFolded(its, inner) : [], onHead: () => setStack([{ kind: "all" }, { kind: "sector", name: s.sec }]) }); }
    } else if (lvl.kind === "all") {
      // Industry or Sub-industry as the top level: one block per sector with a thin header (the sector separator), tiles of the chosen grain inside.
      const secs = squarify(tree.map((t) => ({ ...t, v: t.v })), { x: 0, y: 0, w: W, h: H });
      for (const s of secs) { const inner = { x: s.x + 2, y: s.y + 16, w: s.w - 4, h: s.h - 18 };
        const its = groupBy === "industry" ? [...s.inds.entries()].map(([n, rows]) => indItem(n, rows)) : [...bySub(s.all).entries()].map(([n, rows]) => subItem(n, rows)); listAll.push(...its);
        blocks.push({ title: s.sec, sub: "", ret: s.ret[period] ?? null, rect: { x: s.x, y: s.y, w: s.w, h: s.h }, thin: true, tiles: inner.h > 8 && inner.w > 8 ? layoutFolded(its, inner) : [], onHead: () => setStack([{ kind: "all" }, { kind: "sector", name: s.sec }]) }); }
    } else if (lvl.kind === "sector") {
      const s = tree.find((t) => t.sec === lvl.name); if (s) { const its = groupBy === "sub" ? [...bySub(s.all).entries()].map(([n, rows]) => subItem(n, rows)) : [...s.inds.entries()].map(([n, rows]) => indItem(n, rows)); listAll.push(...its);
        blocks.push({ title: s.sec, sub: cr(s.v), ret: s.ret[period] ?? null, rect: { x: 0, y: 0, w: W, h: H }, tiles: layoutFolded(its, full) }); }
    } else if (lvl.kind === "industry") {
      const s = tree.find((t) => t.sec === lvl.sector); const rows = s?.inds.get(lvl.name) ?? []; const it = indItem(lvl.name, rows); const its = [...bySub(rows).entries()].map(([n, rr]) => subItem(n, rr)); listAll.push(...its);
      blocks.push({ title: lvl.name, sub: `${its.length} sub-industries · ${rows.length} stocks · ${cr(it.v)}`, ret: it.ret[period] ?? null, rect: { x: 0, y: 0, w: W, h: H }, tiles: layoutFolded(its, full), onHead: () => setPanel({ kind: "industry", name: lvl.name }) });
    } else if (lvl.kind === "sub") {
      const s = tree.find((t) => t.sec === lvl.sector); const rows = (s?.inds.get(lvl.ind) ?? []).filter((r) => (unmapped(r.sub) ? r.ind : r.sub) === lvl.name); const it = subItem(lvl.name, rows); const its = rows.map(stockItem); listAll.push(...its);
      blocks.push({ title: lvl.name, sub: `${rows.length} stocks · ${cr(it.v)}`, ret: it.ret[period] ?? null, rect: { x: 0, y: 0, w: W, h: H }, tiles: layoutFolded(its, full), onHead: subBy.has(lvl.name) ? () => setPanel({ kind: "theme", name: lvl.name }) : undefined });
    } else {
      listAll.push(...lvl.items);
      blocks.push({ title: lvl.title, sub: `${lvl.items.length} small tiles`, ret: null, rect: { x: 0, y: 0, w: W, h: H }, tiles: layoutFolded(lvl.items, full) });
    }
    return { blocks, listAll };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tree, lvl, period, colour, edge, groupBy, STRUCT, W, H, small]);

  const openItem = (it: Item) => {
    setHover(null);
    if (it.kind === "more") setStack((s) => [...s, { kind: "more", title: `${it.n} smaller tiles` + (lvl.kind === "all" ? "" : ` in ${"name" in lvl ? lvl.name : lvl.kind === "more" ? lvl.title : ""}`), items: it.members ?? [] }]);
    else if (it.kind === "sector") setStack([{ kind: "all" }, { kind: "sector", name: it.label }]);
    else if (it.kind === "industry") setStack([{ kind: "all" }, { kind: "sector", name: it.parent! }, { kind: "industry", name: it.label, sector: it.parent! }]);
    else if (it.kind === "sub") { const r0 = rowsBy.get((subBy.get(it.label)?.members ?? [])[0] ?? "") ?? uni.ok.find((r) => r.ind === it.ind); const sec = r0?.sector ?? ""; const ind = it.ind ?? r0?.ind ?? "";
      setStack([{ kind: "all" }, { kind: "sector", name: sec }, { kind: "industry", name: ind, sector: sec }, { kind: "sub", name: it.label, ind, sector: sec }]); }
    else if (it.kind === "stock") setPanel({ kind: "stock", sym: it.key });
  };

  /* v2 rail data (pure functions in mapV2Data.ts) */
  const secRows = useMemo(() => sectorStrips(edge?.idx ?? null, edge?.idxDates ?? null, new Map(tree.map((t) => [t.sec, t.all.length]))), [edge, tree]);
  const slopes = useMemo(() => industrySlopes(edge?.industries ?? null, (n) => indBy.has(n)), [edge, indBy]);
  const shift = useMemo(() => phaseShift(edge?.phase?.sectors ?? null, edge?.phase?.industries ?? null), [edge]);
  const rootStyle = { minHeight: "100vh" } as CSSProperties;
  /* 9 Nov fix (review FIX-6): every hook runs before the early returns, so a missing today_slice.json shows the sentence below instead of a blank page. */
  const breadthBy = useMemo(() => { const m = new Map<string, { up: number; n: number }>(); for (const r of slice?.rows ?? []) { const v = r.ret[period]; if (v == null) continue; for (const k of [`ind:${r.ind}`, `sub:${r.sub}`, `sec:${r.sector}`]) { const e = m.get(k) ?? { up: 0, n: 0 }; e.n += 1; if (v > 0) e.up += 1; m.set(k, e); } } return m; }, [slice, period]);
  const topKeys = useMemo(() => new Set(view.blocks.flatMap((b) => b.tiles).filter((t) => t.kind !== "more" && t.ret[period] != null).sort((a, b) => Math.abs(b.ret[period] ?? 0) * b.v - Math.abs(a.ret[period] ?? 0) * a.v).slice(0, 8).map((t) => t.key)), [view, period]);
  const secMoney = useMemo(() => new Map(tree.map((t) => [t.sec, t.v])), [tree]);
  const nodata = `The money map could not load today's prices (today_slice.json: ${err}). Nothing on this screen can be drawn without it; the nightly build writes it.`;
  if (err && typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return <div className="satmaps-app dc-root" data-screen="map-clean" data-look="clean"><div className="sm-root"><Masthead current="map" onNav={onNav} /></div><main className="dc pc" data-el="PC"><h1>Where the money went</h1><p className="dc-empty" data-el="M2-NODATA">{nodata}</p></main></div>;
  if (err) return <div className="satmaps-app t2-root m2-root" style={rootStyle} data-screen="map-v2"><div className="sm-root"><Masthead current="map" onNav={onNav} /></div><main className="t2 m2"><p className="t2-grey" data-el="M2-NODATA">The money map could not load today's prices (today_slice.json: {err}). Nothing on this screen can be drawn without it; the nightly build writes it.</p></main></div>;
  if (!slice) return <div className="sm-root" style={rootStyle}><div className="sm-empty" aria-busy="true">Loading map…</div></div>;
  const S = slice.statRow; const needle = q.trim().toUpperCase();
  const totalCr = uni.ok.reduce((a, r) => a + (r.adtvCr ?? 0), 0);
  const crumbs = stack.map((l, i) => ({ i, t: l.kind === "all" ? (small ? "All sectors" : "All") : l.kind === "more" ? l.title : l.name }));
  const b50 = formatBreadthPrint(RGM?.breadthPct, "above50");
  const stateHover = `Older verdict: ${MON?.verdict.verdict ?? "not read"}. W3 index ${fmtPct(RGM?.idx3Pct, 2)} vs cut ${fmtPct(RGM?.flushCutPct, 2)}. Legacy: ${S.regime} · ${S.sessionsSinceFlip} sessions${S.substate ? `, substate ${S.substate}` : ""}. Risers minus fallers today: ${S.netBreadth > 0 ? "+" : ""}${S.netBreadth}. Above the 50-day average: ${b50.hover}`;
  const { likes: edgeLikes, watch: edgeWatch } = edgeCounts(edge?.industries ?? null);
  const eff = ds.doc?.state.effective_state ?? ds.doc?.state.small_mid_state ?? null;
  const mood: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  /* No payload carries an edge-engine ledger by mood (decision_strip.lanes has no MAP lane): n = 0, so the word is "Not enough proof yet in <mood> markets". */
  const edgeVerdict = moodVerdictWord(undefined, mood, 0);
  const upKey = (it: Item) => (it.kind === "industry" ? `ind:${it.label}` : it.kind === "sub" ? `sub:${it.label}` : `sec:${it.label}`);
  const heroIn = view.listAll.filter((it) => it.kind !== "stock" && it.kind !== "more").map((it) => { const e = breadthBy.get(upKey(it)); return { label: it.label, ret: it.ret[period] ?? null, v: it.v, up: e?.up ?? null, n: e?.n ?? null }; });
  const hero = mapHeroWords(heroIn, windowPhrase(period));
  const moodOf = (d: string): Mood | null => { const s = cal.doc?.sessions?.[d]; return ((s?.mood as Mood | undefined) ?? (s?.router ? MOOD_OF_STATE[s.router] : undefined)) ?? null; };
  const moreOn = (theme ? 1 : 0) + (universe !== "all" ? 1 : 0) + (liq > 0 ? 1 : 0) + (q ? 1 : 0);

  const colourKey = colour === "edge" ? <>edge engine: {EDGE_LEGEND.map((v) => { const w = mapEdgeWord(v); return <i key={v} title={`Raw code ${v}. ${w.hover}`} style={{ background: EDGE_FILL[v] }} className={v === "WAIT" || v === "EDGE" ? "is-dark" : ""}>{w.body}</i>; })}</>
    : colour === "phase" ? <>phase {Object.entries(PHASES).map(([k, v]) => <i key={k} style={{ background: v.fill, color: v.ink }} title={`${k}: ${v.sub}`}>{k} <small>{v.sub}</small></i>)}<i style={{ background: Tv.sunken }} title="FEW STOCKS: under 4 stocks, no phase">few stocks <small>under 4, no phase</small></i></>
    : colour === "rank" ? <>places moved in the ranking over {rankWin === "5D" ? "5 days" : "20 days"} <span className="mp-ramp">{RAMP.map((c) => <i key={c} style={{ background: c }} />)}</span> fell → climbed</>
    : colour === "reactor" ? <>stocks surging today: {MAP_REACTOR_CHIPS.map(([t, c], i) => <i key={t} style={{ background: [Tv.sunken, Tv.skyTint, Tv.sky, BLUE][i] }} className={i === 3 ? "is-dark" : ""} title="Volume surge (Reactor score)">{c}</i>)}</>
    : colour === "flow" ? <>Flow: {STRUCT === null ? "structure.json not served yet" : "stock tiles with funds or promoters buying (being tested)"}</>
    : <>{colour === "rel" ? "return minus the Nifty 500" : "money-weighted return"} {windowPhrase(period)} <span className="mp-ramp">{RAMP.map((c) => <i key={c} style={{ background: c }} />)}</span> −{SPAN[period]}% → +{SPAN[period]}%</>;
  const colourWord = COLOURS.find(([k]) => k === colour)?.[1] ?? "Return";
  const drawers = (
    <div className="t2-drawers m2-drawers" data-el="M2-DRAWERS">
      <p className="coherence-explainer t2-explain" data-explains="map" data-el="M2-EXPLAIN">{MAP_V2_EXPLAIN}</p>
      <div className="t2-drow">
        <Lazy label={`Read all values (${view.listAll.length})`} el="M2-D-VALUES">{() => <ValueTable items={view.listAll} mkt={mkt} onOpen={openItem} />}</Lazy>
        <Lazy label="Sector lead, 20 sessions" el="M2-D-LEAD">{() => <SectorHeat rows={secRows} moodOf={moodOf} onOpen={(s) => setStack([{ kind: "all" }, { kind: "sector", name: s }])} />}</Lazy>
        <Lazy label="Sector returns 1D · 1M · 3M" el="M2-D-SECTORS">{() => <SectorPanels tree={tree} onOpen={(s) => setStack([{ kind: "all" }, { kind: "sector", name: s }])} />}</Lazy>
        <Lazy label={`All moves this week (${shift.moves.length})`} el="M2-D-MOVES">{() => (edge?.phase ? <NewLost edge={edge} known={subBy} onOpen={(k, n) => (k === "sector" ? setStack([{ kind: "all" }, { kind: "sector", name: n }]) : setPanel({ kind: k === "industry" ? "industry" : "theme", name: n }))} /> : <p className="t2-grey">Phase data not read.</p>)}</Lazy>
        <Lazy label="Sub-industries climbing" el="M2-D-SUB">{() => (edge ? <RankSlope edge={edge} of={slopeOf} setOf={setSlopeOf} known={slopeOf === "industries" ? indBy : subBy} onOpen={(n) => setPanel({ kind: slopeOf === "industries" ? "industry" : "theme", name: n })} /> : <p className="t2-grey">Rank data not read.</p>)}</Lazy>
      </div>
    </div>
  );
  const footer = <div className="sm-root m2-footer" data-el="M2-FOOTER"><div className="sm-footer">Analytics tool &mdash; not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.</div></div>;
  /* tile label: truncated to the tile's width with an ellipsis (never shrunk below 12 px); too narrow → hover only */
  const tileName = (t: Item & Rect & { more?: boolean }) => {
    if (t.more) return t.label;
    if (t.w < 56 || t.h < 30) return "";
    const s = `${signGlyph(t)}${t.label}`; const big = t.w >= 110 && t.h >= 50; const fit = Math.floor((t.w - 12) / (big ? 8.8 : 7.8));
    /* 9 Nov (review): a stub such as "Insu…" names nothing, so a name is cut only when 10 or more letters still show; otherwise the tile carries no text and the name is in its hover */
    return fit >= s.length ? s : fit - 1 >= 12 ? `${s.slice(0, fit - 1)}…` : "";
  };
  /* tile figure, band value and band hover: one expression each, shared by the classic and the clean look */
  const figure = (t: Item) => colour === "reactor" ? (t.kind === "stock" ? (t.reactor != null ? `${t.reactor.toFixed(1)} today` : "—") : t.surge != null ? `${t.surge}% surging today` : "—") : colour === "rank" && t.pi ? `${(rankWin === "5D" ? t.pi.rk5 : t.pi.rk20) >= 0 ? "▲" : "▼"}${Math.abs(rankWin === "5D" ? t.pi.rk5 : t.pi.rk20)} in ${rankWin === "5D" ? "5 days" : "20 days"} · #${t.pi.rk}` : colour === "phase" && t.pi ? (t.pi.few ? "few stocks" : t.pi.ph ?? "—") : colour === "rel" ? `${fmtPct(t.val, 1)} ${windowPhrase(period)}` : `${fmtPct(t.ret[period] ?? null, 1)} ${windowPhrase(period)}`;
  const bandValue = (b: CleanBlock) => (b.ret == null ? "–" : `${b.ret >= 0 ? "▲" : "▼"} ${fmtPct(b.ret, 1)} ${windowPhrase(period)}`);
  const headTitleOf = (b: CleanBlock) => { const nums = `${b.title}${b.sub ? ` · ${b.sub}` : ""} · ${bandValue(b)}`; return b.onHead ? `${nums}. ${lvl.kind === "industry" ? "Open the industry edge panel" : lvl.kind === "sub" ? "Open the theme edge panel" : `Zoom into ${b.title}`}` : nums; };
  const find = () => { if (!needle) return; const r = rowsBy.get(needle); if (r) setPanel({ kind: "stock", sym: r.s }); else { const g = slice.groups.industry.find((x) => x.name.toUpperCase().includes(needle) && !unmapped(x.name)); if (g) openItem({ key: "ind:" + g.name, label: g.name, parent: g.sector ?? "", kind: "industry", v: 0, val: null, ret: {} }); } };
  const dimOf = (t: Item) => (liq > 0 && liqMode === "dim" && t.kind === "stock" && t.v < liq) || !!(needle && t.kind !== "more" && !t.label.toUpperCase().includes(needle));
  const notDrawn = `${uni.unm} unmapped · ${uni.noT.length} with no turnover${uni.filtered ? ` · ${uni.filtered} filtered out` : ""}${uni.noT.length ? `. No turnover: ${uni.noT.slice(0, 20).join(", ")}` : ""}`;

  const panelEl = panel && (
        <div className="np-scrim" onClick={() => setPanel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: "94%" }} role="dialog" aria-modal="true" aria-label={"sym" in panel ? panel.sym : panel.name} onClick={(e) => e.stopPropagation()}>
            {!edge ? <div className="sm-empty">Edge data is loading…</div> : panel.kind === "theme" ? (() => { const g = subBy.get(panel.name) as Group;
              return <EdgeThemeDrawer parents={{ ind: g.ind ?? undefined, sector: g.sector ?? undefined }} kind="theme" name={panel.name} t={edge.themes[panel.name]} edge={edge} rowsBy={rowsBy} members={g.members}
                meta={`${g.sector} › ${g.ind} · sub-industry · ${g.count} stocks · ₹${g.turnoverCr ?? "—"} Cr/day`} onStock={(s) => setPanel({ kind: "stock", sym: s })} onClose={() => setPanel(null)} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />; })() : panel.kind === "industry" ? (() => { const g = indBy.get(panel.name) as Group;
              return <EdgeThemeDrawer parents={{ sector: g.sector ?? undefined }} kind="industry" name={panel.name} t={edge.industries[panel.name]} edge={edge} rowsBy={rowsBy} members={g.members}
                meta={`${g.sector} · industry · ${g.count} stocks · ₹${g.turnoverCr ?? "—"} Cr/day`} onStock={(s) => setPanel({ kind: "stock", sym: s })} onClose={() => setPanel(null)} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />; })()
              : <EdgeStockDrawer sym={panel.sym} r={rowsBy.get(panel.sym)} e={edge.stocks[panel.sym]} edge={edge} rowsBy={rowsBy} onClose={() => setPanel(null)}
                onGroup={(n) => { if (subBy.has(n)) setPanel({ kind: "theme", name: n }); else if (indBy.has(n)) setPanel({ kind: "industry", name: n }); }} legacy={<div className="sm-empty">The previous panel is on Today.</div>} />}
          </div>
        </div>
);
  /* clean look (12 Nov 2026): the same levels, lists and documents drawn natively in the DESK's language (MapClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="map-clean" data-look="clean">
      <div className="sm-root"><Masthead current="map" onNav={onNav} /></div>
      <HonestyLine screen="map" what="where today's money went" doText="find the groups that led" />
      <MapClean docs={{ ds: ds.doc, cal: cal.doc, ms: ms.doc, ready: ds.ready && cal.ready && ms.ready }} session={slice.session} stateHover={stateHover}
        hero={hero} heroIn={heroIn} money={{ text: cr(totalCr), title: `${uni.ok.length} mapped stocks with 20-day traded value (today_slice.json rows adtvCr)`, mapped: uni.ok.length }} cr={cr}
        b50={{ pct: RGM?.breadthPct, hover: `${b50.hover} regime.breadthPct (the one breadth number every screen prints). Weak below 40, mixed 40-60, strong above 60. Risers minus fallers today: ${S.netBreadth > 0 ? "+" : ""}${S.netBreadth}.` }}
        edge={{ status: mapEdgeStatus(edgeLikes, edgeWatch), verdict: edgeVerdict, likes: edgeLikes, watch: edgeWatch, title: `Industries with an EDGE verdict: ${edgeLikes ?? "not read"}; with WATCH: ${edgeWatch ?? "not read"} (edge.json industries[].verdict). Evidence: no ledger of edge-engine verdicts by mood exists yet.` }}
        ctl={{ period, setPeriod, groupBy, setGroupBy: (k) => { setGroupBy(k); setStack([{ kind: "all" }]); }, colour, setColour, colours: COLOURS, rankWin, setRankWin, q, setQ, onFind: find,
          theme, setTheme, themes: slice.groups.theme.filter((t) => t.count > 0 && !unmapped(t.name)).map((t) => t.name).sort(), universe, setUniverse, liq, setLiq, liqs: LIQ, liqMode, setLiqMode, reset: () => { setTheme(""); setUniverse("all"); setLiq(0); setQ(""); } }}
        view={view} lvl={lvl} crumbs={crumbs} onCrumb={(i) => setStack((s) => s.slice(0, i + 1))} colRef={colRef} W={W} H={H} small={small} span={SPAN[period]} notDrawn={notDrawn}
        headTitle={headTitleOf} bandValue={bandValue} tailwind={(b) => (lvl.kind === "industry" || lvl.kind === "sub" ? RD?.groups[lvl.kind === "sub" ? "theme" : "industry"][b.title] : undefined)}
        figure={figure} dimOf={dimOf}
        flowOn={(k) => flowFired(STRUCT, k)} flowReady={STRUCT !== null} breadthOf={(t) => { const e = breadthBy.get(upKey(t)); return e && e.n ? e : null; }} mkt={mkt} openItem={openItem}
        secRows={secRows} secMoney={secMoney} moodOf={moodOf} onSector={(s) => setStack([{ kind: "all" }, { kind: "sector", name: s }])}
        slopes={slopes} onIndustry={(n) => setPanel({ kind: "industry", name: n })}
        shift={shift} onMove={(m) => (m.kind === "sector" ? setStack([{ kind: "all" }, { kind: "sector", name: m.name }]) : setPanel({ kind: "industry", name: m.name }))}
        drawers={drawers} explain={MAP_V2_EXPLAIN} />
      {panelEl}
    </div>);

  return (
    <div className="satmaps-app t2-root m2-root" style={rootStyle} data-screen="map-v2">
      <div className="sm-root"><Masthead current="map" onNav={onNav} /></div>
      <HonestyLine screen="map" what="where today's money went" doText="find the groups that led" />
      <main className="t2 m2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} hover={stateHover} />
        <section className="m2-hero" data-el="M2-HERO-BLOCK">
          <h1 className="m2-h" data-el="M2-HERO" title={hero.title}>{hero.text}</h1>
          <p className="m2-status" data-el="M2-STATUS" data-edge={edgeLikes ?? ""} data-watch={edgeWatch ?? ""}>
            <span title={`${uni.ok.length} mapped stocks with 20-day traded value (today_slice.json rows adtvCr)`}><b>{cr(totalCr)}</b> a day on the map</span>
            <Above50 w={small ? 120 : 200} pct={RGM?.breadthPct} hover={`${b50.hover} regime.breadthPct (the one breadth number every screen prints). Weak below 40, mixed 40-60, strong above 60. Risers minus fallers today: ${S.netBreadth > 0 ? "+" : ""}${S.netBreadth}.`} />
            <span title={`Industries with an EDGE verdict: ${edgeLikes ?? "not read"}; with WATCH: ${edgeWatch ?? "not read"} (edge.json industries[].verdict). Evidence: no ledger of edge-engine verdicts by mood exists yet.`}>{mapEdgeStatus(edgeLikes, edgeWatch)} · <b>{edgeVerdict}</b></span>
          </p>
        </section>
        <div className="m2-grid">
          <div className="m2-left" ref={colRef}>
          <Block n={1} q="Where did the money go?" el="M2-B1" className="m2-b1" side={<span className="m2-win" role="group" aria-label="Window" data-el="M2-WIN">{PERIODS.map((p) => <button type="button" key={p} className={p === period ? "is-on" : ""} aria-pressed={p === period} onClick={() => setPeriod(p)}>{p}</button>)}</span>}>
            <div className="m2-cap" data-el="M2-CAP">
              <span className="m2-crumbs">{crumbs.map((c, i) => <span key={c.i}>{i > 0 && " › "}<button type="button" className={c.i === crumbs.length - 1 ? "is-on" : ""} onClick={() => setStack((s) => s.slice(0, c.i + 1))}>{c.t}</button></span>)}</span>
              <span>· area = <HoverTerm term="Names not drawn" detail={notDrawn}>money traded a day</HoverTerm></span>
              {colour === "ret" || colour === "rel" ? <span data-chart-label title={`Nifty 500 ${windowPhrase(period)} ${fmtPct(mkt[period], 2)}`}>· {colour === "rel" ? "vs Nifty 500" : "return"} <span className="m2-ramp" aria-hidden="true">{RAMP.map((c) => <i key={c} style={{ background: c }} />)}</span> −{SPAN[period]}% … +{SPAN[period]}% {windowPhrase(period)}</span> : <span className="m2-ckey" data-chart-label>· colour = {colourKey}</span>}
              <span data-el="M2-SCOPE">· all states (no per-mood data yet)</span>
              <details className="m2-pop" data-el="M2-POP">
                <summary>Colour and grouping ▸{moreOn > 0 || colour !== "ret" || groupBy !== "sector" ? ` (${colourWord}${moreOn ? `, ${moreOn} filters` : ""})` : ""}</summary>
                <div className="m2-pop-body">
        <div className="sm-seg" role="group" aria-label="Group by"><span className="mp-seglab">GROUP</span>{([["sector", "Sector"], ["industry", "Industry"], ["sub", "Sub-industry"]] as [GroupBy, string][]).map(([k, t]) => <span key={k} className={k === groupBy ? "is-selected" : ""} aria-pressed={k === groupBy} {...act(() => { setGroupBy(k); setStack([{ kind: "all" }]); })}>{t}</span>)}</div>
        <div className="sm-seg" role="group" aria-label="Colour by"><span className="mp-seglab">COLOUR</span>{COLOURS.map(([k, t]) => <span key={k} className={k === colour ? "is-selected" : ""} aria-pressed={k === colour} title={k === "reactor" ? "Volume surge (the Reactor score): it rises when trades are bigger than usual and more shares are taken for delivery. A usual day scores about 3.15; 5.0 or more is a surge. It does not say buy or sell." : undefined} {...act(() => setColour(k))}>{t}</span>)}</div>
        {colour === "rank" && <div className="sm-seg" role="group" aria-label="Rank change window">{(["5D", "20D"] as const).map((k) => <span key={k} className={k === rankWin ? "is-selected" : ""} {...act(() => setRankWin(k))}>{k === "5D" ? "5 days" : "20 days"}</span>)}</div>}
          <div className="m2-filters">
            <input className="sm-input" placeholder="find ticker / industry" aria-label="Find a ticker or industry" style={{ width: 170 }} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") find(); }} />
            <select className="sm-select" aria-label="Theme filter" value={theme} onChange={(e) => setTheme(e.target.value)}><option value="">all themes</option>{slice.groups.theme.filter((t) => t.count > 0 && !unmapped(t.name)).map((t) => t.name).sort().map((n) => <option key={n} value={n}>{n}</option>)}</select>
            <select className="sm-select" aria-label="Universe" value={universe} onChange={(e) => setUniverse(e.target.value as "all" | "ipo")}><option value="all">all stocks</option><option value="ipo">recent IPOs (1Y)</option></select>
            <select className="sm-select" aria-label="Minimum traded value" value={liq} onChange={(e) => setLiq(+e.target.value)}>{LIQ.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
            {liq > 0 && <div className="sm-seg" role="group" aria-label="Below the minimum">{(["dim", "hide"] as const).map((m) => <span key={m} className={m === liqMode ? "is-selected" : ""} {...act(() => setLiqMode(m))}>{m}</span>)}</div>}
            {(theme || universe !== "all" || liq > 0 || q) && <span className="mp-reset" {...act(() => { setTheme(""); setUniverse("all"); setLiq(0); setQ(""); })}>reset</span>}
          </div>
                </div>
              </details>
            </div>
          <div className="m2-map" style={{ width: W + 4, height: H + 4 }}>
          <div className="mp-map" style={{ width: W + 4, height: H + 4, position: "relative" }}>
            <F13NestedTreemap width={W} height={H} style={{ margin: 0 }}
              blocks={view.blocks.map((b): TmBlock => { const value = bandValue(b); const f = lvl.kind === "all" ? fitBand(b.title, b.sub, value, b.rect.w - 2) : { title: b.title, sub: b.sub, value };
                return { key: b.title, title: f.title, sub: f.sub, rect: { x: b.rect.x + 1, y: b.rect.y + 1, w: b.rect.w - 2, h: b.rect.h - 2 }, thin: b.thin, onHead: b.onHead, headTitle: headTitleOf(b),
                extra: <>{(lvl.kind === "industry" || lvl.kind === "sub") && <TailwindBar g={RD?.groups[lvl.kind === "sub" ? "theme" : "industry"][b.title]} w={40} />}{(lvl.kind === "industry" || (lvl.kind === "sub" && b.onHead)) && <u className="mp-edge-link">{lvl.kind === "sub" ? "THEME" : "INDUSTRY"} EDGE PANEL ▸</u>}</>,
                value: f.value }; })}
              tiles={view.blocks.flatMap((b) => b.tiles).map((t) => ({ ...t, more: t.kind === "more" }))}
              fill={(t) => fill(t)} dark={(t) => [BLUE, Tv.up, RAMP[8], RAMP[0], RAMP[1], Tv.down].includes(fill(t))}
              name={tileName}
              value={(t) => (!t.more && (!topKeys.has(t.key) || !tileName(t)) ? "" : /* 9 Nov: a figure is never drawn on a tile whose name is hidden */ t.more ? t.label : t.w < 100 ? "" : figure(t))}
              dim={dimOf}
              aria={(t) => `${t.label} ${t.kind === "more" ? "" : fmtPct(t.ret[period] ?? null, 1)}`} onTile={openItem}
              onHover={(t, e) => { if (!t || !e) { setHover(null); return; } const host = (e.currentTarget as HTMLElement).closest(".lf-tm") as HTMLElement; const r = host.getBoundingClientRect(); setHover({ it: t, x: (e.clientX - r.left) / z, y: (e.clientY - r.top) / z }); }}>
              {hover && <Tip it={hover.it} x={hover.x} y={hover.y} period={period} mkt={mkt} />}
            </F13NestedTreemap>
            <div className="mp-overlay" aria-hidden="true">
              {view.blocks.flatMap((b) => b.tiles).filter((t) => t.kind === "industry" || t.kind === "sub" || t.kind === "sector").map((t) => {
                const key = t.kind === "industry" ? `ind:${t.label}` : t.kind === "sub" ? `sub:${t.label}` : `sec:${t.label}`;
                const e = breadthBy.get(key); if (!e || e.n === 0 || t.w < 24) return null;
                const pct = Math.round((100 * e.up) / e.n);
                const one = !!(t.pi as { one?: boolean } | undefined)?.one;
                return (
                  <span key={"o" + t.key}>
                    <i className="mp-ul" style={{ left: t.x + 4, top: t.y + t.h - 6, width: Math.max(0, t.w - 8) }} title={`${e.up} of ${e.n} members up (${pct}%)`}><b style={{ width: `${pct}%` }} /></i>
                    {one && <i className="mp-hatch tex-hatch" style={{ left: t.x, top: t.y, width: t.w, height: t.h }} title="one stock made most of the move" />}
                  </span>
                );
              })}
            </div>
          </div>
          </div>
          <p className="m2-tkey" data-el="M2-TKEY" data-chart-label><span><i className="k-more" />+N more = small groups folded together, click to open</span><span><i className="k-one" />stripes = one stock made most of the move</span><span className="t2-keys m2-older">Older views: LAB › Retired</span></p>
          </Block>
          {!small && drawers}
          {!small && footer}
          </div>
          <div className="m2-right">
            <Block n={2} q="Which sectors lead, new or continuing?" el="M2-B2">
              <RotationMap rows={secRows} money={secMoney} small={small} moodOf={moodOf} onOpen={(s) => setStack([{ kind: "all" }, { kind: "sector", name: s }])} />
            </Block>
            <Block n={3} q="Which industries are climbing the ranks?" el="M2-B3">
              <IndustrySlope rows={slopes.rows} N={slopes.N} climbed10={slopes.climbed10} onOpen={(n) => setPanel({ kind: "industry", name: n })} />
            </Block>
            <Block n={4} q="What changed this week?" el="M2-B4">
              <PhaseShiftBlock wk={shift.wk} now={shift.now} total={shift.total} moves={shift.moves} face={small ? 4 : 2}
                onOpen={(m) => (m.kind === "sector" ? setStack([{ kind: "all" }, { kind: "sector", name: m.name }]) : setPanel({ kind: "industry", name: m.name }))} />
            </Block>
          </div>
        </div>
        {small && drawers}
        {small && footer}
      </main>

      {panelEl}
    </div>
  );
}

/* Closed drawer that mounts its v1 body only when opened (same grammar as COMMAND v2). */
function Lazy({ label, el, children }: { label: string; el: string; children: () => ReactNode }) {
  const [open, setOpen] = useState(false);
  return <details className="t2-drawer m2-drawer" data-el={el} onToggle={(e) => setOpen(e.currentTarget.open)}><summary>{label}</summary>{open && <div className="t2-dbody m2-dbody">{children()}</div>}</details>;
}

/* Hover readout: every window (the legacy industry tooltip showed "—" for 3D…6M; these come from the slice's money-weighted industry returns). */
function Tip({ it, x, y, period, mkt }: { it: Item; x: number; y: number; period: Period; mkt: Record<string, number | null> }) {
  const left = x > 1000 ? x - 300 : x + 16;
  return (
    <div className="mp-tip" style={{ left, top: Math.min(y + 14, 330) }}>
      <b>{it.label}</b>{it.parent && it.kind !== "more" && <em>{it.parent}</em>}
      {it.kind === "more" ? <div>{it.n} tiles too small to draw — click to open them</div> : <>
        <table><tbody><tr>{PERIODS.map((p) => <th key={p} className={p === period ? "is-on" : ""}>{p}</th>)}</tr>
          <tr>{PERIODS.map((p) => <td key={p} className={tone(it.ret[p])}>{it.ret[p] == null ? "—" : `${it.ret[p]! > 0 ? "+" : ""}${it.ret[p]!.toFixed(1)}`}</td>)}</tr></tbody></table>
        <div>{cr(it.v)}/day · vs Nifty 500 {windowPhrase(period)} {fmtPct(it.ret[period] != null && mkt[period] != null ? it.ret[period]! - mkt[period]! : null, 1)} · {it.kind === "stock" ? `volume surge score ${it.reactor != null ? it.reactor.toFixed(1) : "—"} today` : `${it.surge ?? 0}% surging today${it.top ? ` · busiest ${it.top}` : ""}`}{it.n ? ` · ${it.n} stocks` : ""}</div>
        {it.verdict && <div>edge: <VerdictStamp v={it.verdict} small /></div>}
        {it.pi?.few && <div className="mp-tph"><i style={{ background: Tv.sunken }}>FEW STOCKS</i> under 4 stocks, no phase</div>}
        {it.pi?.ph && <div className="mp-tph"><i style={{ background: PHASES[it.pi.ph]!.fill, color: PHASES[it.pi.ph]!.ink }}>{it.pi.ph}</i> {PHASES[it.pi.ph]!.sub}{it.pi.phWk && it.pi.phWk !== it.pi.ph ? ` · was ${it.pi.phWk}` : ""}</div>}
        {it.pi && <div>rank #{it.pi.rk}/{it.pi.n} · {it.pi.rk5 >= 0 ? "▲" : "▼"}{Math.abs(it.pi.rk5)} in 5 days · {it.pi.rk20 >= 0 ? "▲" : "▼"}{Math.abs(it.pi.rk20)} in 20 days</div>}
        {it.pi?.warn && <div className={"mp-tflag " + it.pi.warn}>{WARN_WORDS[it.pi.warn]}</div>}
        {it.pi?.div && <div className="mp-tflag div">{DIV_WORDS[it.pi.div]}</div>}
        {it.pi?.one && <div className="mp-tflag one">One-stock move: {it.pi.one[0]} made {Math.round(it.pi.one[1] * 100)}% of the gains (20 sessions)</div>}
      </>}
    </div>
  );
}

/* What changed this week (5 sessions): phase moves, edge verdict gained/lost, entered/left the top 25. Click opens the panel. */
type Ev = { k: "sector" | "industry" | "theme"; n: string; t: string; w: number };
function NewLost({ edge, known, onOpen }: { edge: EdgeData; known: Map<string, Group>; onOpen: (k: Ev["k"], n: string) => void }) {
  const [open, setOpen] = useState(false);
  const P = edge.phase!; const nu: Ev[] = [], lo: Ev[] = [];
  const add = (k: Ev["k"], src: Record<string, PhaseInfo>) => { for (const [n, p] of Object.entries(src)) { if (unmapped(n) || p.few) continue;
    if (p.edge && !p.edgeWk) nu.push({ k, n, t: "EDGE verdict", w: 100 }); if (!p.edge && p.edgeWk) lo.push({ k, n, t: "lost EDGE", w: 100 });
    if (p.ph !== p.phWk && p.ph && p.phWk) { if (p.ph === "POWERING UP" || p.ph === "TURNING UP") nu.push({ k, n, t: p.ph.toLowerCase(), w: (p.ph === "POWERING UP" ? 60 : 40) + p.rk5 }); if (p.phWk === "POWERING UP" || p.ph === "FALLING BACK") lo.push({ k, n, t: p.ph.toLowerCase(), w: (p.phWk === "POWERING UP" ? 60 : 40) - p.rk5 }); }
    if (k !== "sector" && p.rk <= 25 && p.rkWk > 25) nu.push({ k, n, t: `top 25 (#${p.rk})`, w: 30 + p.rk5 }); if (k !== "sector" && p.rk > 25 && p.rkWk <= 25) lo.push({ k, n, t: `left top 25 (#${p.rk})`, w: 30 - p.rk5 }); } };
  add("sector", P.sectors); add("industry", P.industries); add("theme", P.themes);
  const top = (L: Ev[]) => { const by = new Map<string, Ev>(); for (const e of L.sort((a, b) => b.w - a.w)) { const key = e.k + e.n; if (!by.has(key)) by.set(key, e); } return [...by.values()]; };
  const N = top(nu), Lo = top(lo); const cap = open ? 30 : 3;
  const row = (e: Ev, up: boolean) => <div key={e.k + e.n} className="mp-nl-row" {...act(() => onOpen(e.k, e.n))} title={`Open ${e.n}`}><i className={"mp-nl-k " + e.k}>{e.k === "sector" ? "SEC" : e.k === "industry" ? "IND" : "SUB"}</i><span>{e.n}</span><em className={up ? "up" : "down"}>{e.t}</em></div>;
  return (
    <div className="mp-panel"><h4>What changed this week?</h4><div className="mp-psub">Last 5 sessions</div>
      <div className="mp-nl"><div><b className="up">NEW ▲ {N.length}</b>{N.slice(0, cap).map((e) => row(e, true))}</div><div><b className="down">LOST ▼ {Lo.length}</b>{Lo.slice(0, cap).map((e) => row(e, false))}</div></div>
      {(N.length > 3 || Lo.length > 3) &&<div className="mp-nl-more" {...act(() => setOpen((o) => !o))}>{open ? "show fewer" : "show all"}</div>}
    </div>
  );
}

/* Which industries are climbing into the lead? Slope from rank 20 sessions ago to rank now, top climbers in blue, the rest of the top 10 in grey. */
function RankSlope({ edge, of, setOf, known, onOpen }: { edge: EdgeData; of: "industries" | "themes"; setOf: (o: "industries" | "themes") => void; known: Map<string, Group>; onOpen: (n: string) => void }) {
  const L = Object.entries(of === "industries" ? edge.industries : edge.themes).filter(([n, t]) => !unmapped(n) && known.has(n) && (of === "industries" || (known.get(n)!.count ?? 0) >= 3) && t.rank.length > 1).map(([n, t]) => { const a = t.rank[Math.max(0, t.rank.length - 21)]!; /* v2 fix: 20 sessions back (was rank[0], 60 sessions back, labelled "20 sessions ago") */ return { n, a, b: t.rank[t.rank.length - 1]!, c: a - t.rank[t.rank.length - 1]!, v: t.verdict[0] }; });
  const top = [...L].sort((x, y) => y.c - x.c || x.b - y.b).slice(0, 8);
  const N = Math.max(...L.map((x) => Math.max(x.a, x.b)));
  // spread right-hand labels so they never collide
  const beadUnit = Math.max(1, Math.round(Math.max(1, ...top.map((x) => x.c)) / 14));
  return (
    <div className="mp-panel"><h4>Which {of === "industries" ? "industries" : "sub-industries"} are rising? <span className="mp-pseg">{(["industries", "themes"] as const).map((k) => <i key={k} className={k === of ? "is-on" : ""} {...act(() => setOf(k))}>{k === "themes" ? "sub-ind." : "industries"}</i>)}</span></h4><div className="mp-psub-gap" />
      <ChartCard id="F12" flush title={top[0] ? `${top[0].n} climbed ${top[0].c} places in 20 sessions; ${L.filter((x) => x.c >= 10).length} ${of === "industries" ? "industries" : "sub-industries"} climbed 10 or more` : "No group has a rank history"} sub={`top 8 by 3-month strength · hollow = rank 20 sessions ago · solid = rank now · 1 = strongest`} src="Dumbbell queue · edge engine ranks">
        {/* 9 Nov (review FIX-5): ranks are passed negated (−rank), so F12's sign (to − from) equals places climbed and a 35-place climb prints "▲ 35", not "▼ 35"; positions are unchanged
            (domain −N … −1 = rank N at the left, 1 at the right). hero: false = no Electric Blue row (MAP has no ACT). */}
        <F12DumbbellQueue rows={top.map((d) => ({ key: d.n, label: d.n, from: -d.a, to: -d.b, hero: false, title: `${d.n}: rank ${d.a} twenty sessions ago, rank ${d.b} now (${d.c >= 0 ? "▲" : "▼"} ${Math.abs(d.c)} places)${d.v === "WATCH" || d.v === "EDGE" ? " · " + d.v : ""}` }))}
          domain={[-N, -1]} unit={beadUnit} fmt={(v) => `#${Math.round(-v)}`} delta={(r) => String(Math.abs(r.from - r.to))} onRow={onOpen} labelW={150} rowH={30} deltaW={52} />
      </ChartCard>
    </div>
  );
}

function ValueTable({ items, mkt, onOpen }: { items: Item[]; mkt: Record<string, number | null>; onOpen: (it: Item) => void }) {
  const [sort, setSort] = useState<{ k: string; d: number }>({ k: "v", d: -1 });
  const cols: [string, string, (it: Item) => number | string | null][] = [["label", "Name", (i) => i.label], ["parent", "Parent", (i) => i.parent ?? ""], ["v", "₹ Cr/day", (i) => i.v], ...(["1D", "1M", "3M"] as const).map((p) => [p, p, (i: Item) => i.ret[p] ?? null] as [string, string, (it: Item) => number | null]), ["rel", "vs N500 1M", (i) => (i.ret["1M"] != null && mkt["1M"] != null ? i.ret["1M"]! - mkt["1M"]! : null)], ["reactor", "Surging", (i) => (i.kind === "stock" ? i.reactor ?? null : i.surge ?? null)], ["verdict", "Edge", (i) => i.verdict ?? ""]];
  const f = cols.find((c) => c[0] === sort.k)![2];
  const S = [...items].sort((a, b) => { const x = f(a), y = f(b); if (x == null) return 1; if (y == null) return -1; return (x < y ? -1 : x > y ? 1 : 0) * sort.d; });
  return (
    <table className="mp-vt"><thead><tr>{cols.map(([k, t]) => <th key={k} {...act(() => setSort((s) => ({ k, d: s.k === k ? -s.d : -1 })))}>{t}{sort.k === k ? (sort.d < 0 ? " ▼" : " ▲") : ""}</th>)}</tr></thead>
      <tbody>{S.map((it) => <tr key={it.key} {...act(() => onOpen(it))}>{cols.map(([k, , g]) => { const v = g(it); return <td key={k} className={typeof v === "number" && k !== "v" && k !== "reactor" ? tone(v) : ""}>{k === "verdict" ? <VerdictStamp v={it.verdict} small /> : typeof v === "number" ? (k === "v" ? v.toFixed(1) : k === "reactor" ? v.toFixed(1) : `${v > 0 ? "+" : ""}${v.toFixed(1)}%`) : (v ?? "—") as ReactNode}</td>; })}</tr>)}</tbody></table>
  );
}
