/* MAP in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (no classic block in a new card).
   Same documents and the same functions as the classic face: MapScreen computes the treemap levels (squarify / layoutFolded), the hero
   (mapHeroWords), sector strips and tails (sectorStrips / leadTail), rank slopes (industrySlopes) and the phase shift (phaseShift) once
   and hands the results to both looks, so no number can differ. Each card answers one question:
   1 where the money is (treemap: area = money a day, colour = move, cells are buttons that drill or open),
   2 who leads and who is turning (rotation quadrant with 3-session trails), 3 who is climbing the ranks (slope lines),
   4 what changed this week (phase counts a week ago vs now, the change as diverging bars, every phase move).
   The classic drawers sit unchanged in the last card. */
import { useMemo, useState, type ReactNode, type RefObject } from "react";
import { buildRibbon, MOOD_OF_STATE, tierHeadline, type Mood } from "@/lib/deskData";
import { breadthWord, edgeVerdictWord, mapEdgeWord, mapPhaseWord, MAP_REACTOR_CHIPS, PHASE_WORDS } from "@/lib/plain";
import { PERIODS, fmtPct, type Period } from "@/lib/todaySlice";
import { Card, Seg, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import { windowPhrase } from "../today/todayWords";
import { PHASES, WARN_WORDS, DIV_WORDS } from "../today/edge/EdgeDrawer";
import { EXPLAIN as RD_EXPLAIN } from "@/components/readings/Readings";
import { fitBand, PHASE_ORDER, TAIL_N, type HeroBlock, type PhaseMove, type SectorStrip, type Slope } from "./mapV2Data";
import { QUAD_WORD, shortSector } from "./RotationMap";
import type { MoodCal, MState, Strip } from "./MapV2Blocks";
import type { ColourBy, GroupBy, Item, Level, Rect } from "./MapScreen";
import { MoodStrip, PageHead } from "@/views/clean/MoodStrip";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./map-clean.css";
import { FreshGroupsCard, FreshLead } from "@/views/clean/FreshCards";
import { SecHead } from "@/views/clean/dates";

const day = (iso?: string) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const sg = (v: number | null | undefined, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" }; /* same rule as the classic band (MapV2Blocks.tsx) */
type Quad = "lead" | "fade" | "new" | "lag";
const quadOf = (x: number, y: number): Quad => (x > 0 ? (y > 0 ? "lead" : "fade") : y > 0 ? "new" : "lag");
const QUAD_GLOSS: Record<Quad, string> = { lead: "ahead over 20 sessions and the last 5", fade: "ahead over 20 sessions, behind over the last 5", new: "behind over 20 sessions, ahead over the last 5", lag: "behind over 20 sessions and the last 5" };
const PH_TONE: Record<string, string> = { "POWERING UP": "ph-pu", "TURNING UP": "ph-tu", "COOLING OFF": "ph-co", "FALLING BACK": "ph-fb" };

export type CleanBlock = { title: string; sub: string; ret: number | null; rect: Rect; thin?: boolean; tiles: (Item & Rect)[]; onHead?: () => void };
export interface MapCleanProps {
  docs: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; ready: boolean };
  session: string; stateHover: string;
  hero: { text: string; title: string; ups: string[]; downs: string[] }; heroIn: HeroBlock[];
  money: { text: string; title: string; mapped: number }; cr: (v: number | null | undefined) => string;
  b50: { pct: number | null | undefined; hover: string };
  edge: { status: string; verdict: string; title: string; likes: number | null; watch: number | null };
  ctl: {
    period: Period; setPeriod: (p: Period) => void; groupBy: GroupBy; setGroupBy: (g: GroupBy) => void; colour: ColourBy; setColour: (c: ColourBy) => void; colours: [ColourBy, string][];
    rankWin: "5D" | "20D"; setRankWin: (w: "5D" | "20D") => void; q: string; setQ: (s: string) => void; onFind: () => void;
    theme: string; setTheme: (s: string) => void; themes: string[]; universe: "all" | "ipo"; setUniverse: (u: "all" | "ipo") => void;
    liq: number; setLiq: (n: number) => void; liqs: [number, string][]; liqMode: "dim" | "hide"; setLiqMode: (m: "dim" | "hide") => void; reset: () => void;
  };
  view: { blocks: CleanBlock[]; listAll: Item[] }; lvl: Level; crumbs: { i: number; t: string }[]; onCrumb: (i: number) => void;
  colRef: RefObject<HTMLDivElement | null>; W: number; H: number; small: boolean; span: number; notDrawn: string;
  headTitle: (b: CleanBlock) => string; bandValue: (b: CleanBlock) => string; tailwind: (b: CleanBlock) => { seg: number | null; why?: string } | undefined;
  figure: (t: Item) => string; dimOf: (t: Item) => boolean; flowOn: (key: string) => boolean | null; flowReady: boolean; breadthOf: (t: Item) => { up: number; n: number } | null;
  mkt: Record<string, number | null>; openItem: (t: Item) => void;
  secRows: SectorStrip[]; secMoney: Map<string, number>; moodOf: (d: string) => Mood | null; onSector: (s: string) => void;
  slopes: { rows: Slope[]; N: number; climbed10: number }; onIndustry: (n: string) => void;
  shift: { wk: Record<string, number>; now: Record<string, number>; total: number; moves: PhaseMove[]; ups: number; downs: number }; onMove: (m: PhaseMove) => void;
  drawers: ReactNode; explain: string;
}

export function MapClean(p: MapCleanProps) {
  const { ds, cal, ms } = p.docs;
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  /* the classic band's ribbon, same expression (large-cap mood by session, today outlined) */
  const ribbon = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: ((ds?.tonight_mood as { large_cap_mood?: string } | null | undefined)?.large_cap_mood as Mood | undefined) ?? (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const effMood = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const large = `${tierHeadline(router, "large")}${phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  const win = windowPhrase(p.ctl.period);
  const heroBy = new Map(p.heroIn.map((b) => [b.label, b]));
  const upB = p.hero.ups[0] ? heroBy.get(p.hero.ups[0]) : undefined, dnB = p.hero.downs[0] ? heroBy.get(p.hero.downs[0]) : undefined;
  const ranked = p.secRows.filter((r) => r.rel20 != null && r.rel5 != null);
  const qn: Record<Quad, number> = { lead: 0, fade: 0, new: 0, lag: 0 }; for (const r of ranked) qn[quadOf(r.rel20!, r.rel5!)] += 1;
  const pct = p.b50.pct;
  const goTo = (s: string) => { p.onSector(s); if (typeof document !== "undefined") document.querySelector("[data-el=PC-TMC]")?.scrollIntoView?.({ behavior: "smooth", block: "start" }); };
  const big = [...p.view.listAll].filter((t) => t.kind !== "more").sort((a, b) => b.v - a.v)[0];
  const top = p.slopes.rows[0];

  return (
    <main className="dc pc" data-el="PC" data-screen="map-clean">
      <header className="fz-top" data-el="PC-TOP"><h1>Where the money went</h1><FreshLead kind="groups" el="PC-LEAD" level="sector" /></header>
<section className="fz-sec" data-el="PC-SEC-FRESH"><SecHead kind="fresh" /><div className="dc-grid"><FreshGroupsCard el="PC-FRESH" level="sector" /></div></section>
<section className="fz-sec" data-el="PC-SEC-NIGHTLY"><SecHead kind="nightly" />
<PageHead side={<MoodStrip el="PC-RIBBON" wrapEl="PC-MOODSTRIP" cells={ribbon} emptyEl="PC-RIBBON-NONE" smallToday={effMood} smallEl="PC-RIB-SMALL" smallTitle="The ribbon is the large-cap mood (mood_calendar history is router-based; the small and mid-cap state is computed live and not kept in the history). Today's small and mid-cap mood is shown here so it is not read off the large-cap cell." />}>
          <p className="cl-hero" data-el="PC-HERO" title={p.hero.title}>{p.hero.text}</p>
          <p className="dc-meta" data-el="PC-META">{day(p.session)} close · {!p.docs.ready ? <span data-el="PC-HEAD-SMALL">Market read loading.</span> : !ds && !ms ? <span data-el="PC-HEAD-SMALL">Market read not built tonight.</span> : <>
            <span data-el="PC-HEAD-SMALL" title={`Effective state ${eff ?? "not read"}: decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${p.stateHover}`}>{tierHeadline(eff, "small")}</span> · <span data-el="PC-HEAD-LARGE">{large}</span></>}</p>
          <p className="dc-meta pc-edge" data-el="PC-EDGE" data-edge={p.edge.likes ?? ""} data-watch={p.edge.watch ?? ""} title={p.edge.title}>{p.edge.status} · <b>{p.edge.verdict}</b></p>
      </PageHead>

      <div className="dc-tiles" data-el="PC-TILES">
        <Tile el="PC-T-MONEY" label="Money traded on the map" value={<span title={p.money.title}>{p.money.text}</span>} sub={`a day (20-day average) · ${p.money.mapped} stocks`} />
        <Tile el="PC-T-UP" tone="teal" label={`Gained most money ${win}`} value={upB ? <button type="button" className="pc-tname" data-group-btn={upB.label} onClick={() => p.openItem(itemFor(p.view.listAll, upB.label))}>{upB.label}</button> : "–"}
          sub={upB ? `${fmtPct(upB.ret, 1)} ${win}${upB.up != null && upB.n ? ` · ${upB.up} of ${upB.n} stocks rose` : ""}` : `no group rose ${win}`} />
        <Tile el="PC-T-DOWN" tone="amber" label={`Lost most money ${win}`} value={dnB ? <button type="button" className="pc-tname" data-group-btn={dnB.label} onClick={() => p.openItem(itemFor(p.view.listAll, dnB.label))}>{dnB.label}</button> : "–"}
          sub={dnB ? `${fmtPct(dnB.ret, 1)} ${win}${dnB.up != null && dnB.n ? ` · ${dnB.up} of ${dnB.n} stocks rose` : ""}` : `no group fell ${win}`} />
        <Tile el="PC-T-LEAD" tone={qn.lead ? "teal" : "ink"} label="Sectors still leading" value={ranked.length ? <>{qn.lead}<small> of {ranked.length}</small></> : "–"} sub="ahead of the Nifty 500 over 20 sessions and the last 5" />
        <Tile el="PC-T-CLIMB" tone={p.slopes.climbed10 ? "teal" : "ink"} label="Industries up 10+ places" value={<>{p.slopes.climbed10}<small> of {p.slopes.N} ranked</small></>} sub="climbed the 3-month strength ranking in 20 sessions" />
        <div className="dc-tile is-ink pc-b50" data-el="PC-T-A50" data-pct={pct ?? ""} title={p.b50.hover}>
          <span className="dc-tile-l">Above their 50-day average</span>
          <b className="dc-tile-v">{pct == null || !Number.isFinite(pct) ? "–" : <>{Math.round(pct)}<small> in 100</small></>}</b>
          {pct != null && Number.isFinite(pct) && <span className="pc-scale" aria-hidden="true"><i className="is-weak" /><i className="is-mixed" /><i className="is-strong" /><b style={{ left: `${Math.max(0, Math.min(100, pct))}%` }} /></span>}
          <span className="dc-tile-s" data-el="PC-B50">{pct == null || !Number.isFinite(pct) ? "breadth not read" : `stocks, today: ${breadthWord(pct)}`}</span>
        </div>
      </div>

      <Controls p={p} />

      <div className="dc-grid">
        <Card el="PC-TMC" title={big ? `1 · ${big.label} trades the most money (${p.cr(big.v)} a day)${p.hero.ups[0] ? `; ${p.hero.ups[0]} gained the most money ${win}` : ""}` : "1 · Where did the money go?"}
          sub={<span className="pc-cap" data-el="PC-CAP">
            <span className="pc-crumbs" data-el="PC-CRUMBS">{p.crumbs.map((c, i) => <span key={c.i}>{i > 0 && " › "}<button type="button" className={c.i === p.crumbs.length - 1 ? "is-on" : ""} onClick={() => p.onCrumb(c.i)}>{c.t}</button></span>)}</span>
            <span> · box size = <span className="pc-hov" data-el="PC-NOTDRAWN" tabIndex={0} title={`Names not drawn: ${p.notDrawn}`}>money traded a day</span> · colour = {p.ctl.colours.find(([k]) => k === p.ctl.colour)?.[1].toLowerCase()} {p.ctl.colour === "ret" || p.ctl.colour === "rel" ? win : ""} · click a box to open it</span>
          </span>}>
          <Treemap p={p} />
        </Card>

        <Card el="PC-ROTC" span="is-7" title={ranked.length ? `2 · ${qn.lead} ${qn.lead === 1 ? "sector still leads" : "sectors still lead"} the Nifty 500 and ${qn.new} ${qn.new === 1 ? "is" : "are"} turning up; ${qn.lag} still lag` : "2 · Which sectors lead, new or continuing?"}
          sub={<span data-el="PC-ROT-SUB">One dot per sector · right = ahead of the Nifty 500 over 20 sessions · up = ahead over the last 5 sessions · dot size = money traded a day · <span data-share="label">all states (no per-mood data yet)</span></span>}>
          <Rotation rows={p.secRows} money={p.secMoney} moodOf={p.moodOf} small={p.small} onOpen={goTo} />
        </Card>

        <Card el="PC-SLOPEC" span="is-5" title={top ? `3 · ${top.name} climbed ${Math.abs(top.climb)} places in 20 sessions; ${p.slopes.climbed10} ${p.slopes.climbed10 === 1 ? "industry" : "industries"} climbed 10 or more` : "3 · Which industries are climbing the ranks?"}
          sub={<span data-el="PC-SLOPE-SUB">Top {p.slopes.rows.length} climbers by places climbed · rank by 3-month strength, #1 = strongest of {p.slopes.N} · <span data-share="label">all states (no per-mood data yet)</span></span>}>
          <Slopes rows={p.slopes.rows} N={p.slopes.N} onOpen={p.onIndustry} />
        </Card>

        <Card el="PC-PHC" title={p.shift.total ? `4 · This week ${p.shift.ups} ${p.shift.ups === 1 ? "group" : "groups"} moved up a phase and ${p.shift.downs} slipped; ${p.shift.now["POWERING UP"]} of ${p.shift.total} industries are powering up (${p.shift.wk["POWERING UP"]} a week ago)` : "4 · What changed this week?"}
          sub={<span data-el="PC-PH-SUB" title={`${p.shift.total} industries with a phase both times, 5 sessions apart (edge.json phase.industries ph / phWk)`}>{p.shift.total} industries with a phase a week ago and now · phase = where a group is in its 3-month trend · <span data-share="label">all states (no per-mood data yet)</span></span>}>
          <Phases shift={p.shift} onOpen={p.onMove} />
        </Card>

        <Card el="PC-MORE" title="Explain this screen" sub="What each word means and every list behind the page, in full">
          <p className="coherence-explainer pc-explain" data-explains="map" data-el="PC-EXPLAIN">{p.explain}</p>
          <p className="pc-older" data-el="PC-OLDER">Older views of this screen: LAB › Retired</p>
          {p.drawers}
        </Card>
      </div>
      <p className="dc-foot" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.">Analytics, not advice</p>
    </section>
</main>
  );
}
/* the group behind a tile name in the hero, so the tile button opens exactly what the classic tile opens */
function itemFor(list: Item[], label: string): Item { return list.find((t) => t.label === label && t.kind !== "more") ?? list[0]!; }

/* ---------- controls: window, grouping, colour, find, more filters, scope ---------- */
function Controls({ p }: { p: MapCleanProps }) {
  const c = p.ctl; const [open, setOpen] = useState(false);
  const on = (c.theme ? 1 : 0) + (c.universe !== "all" ? 1 : 0) + (c.liq > 0 ? 1 : 0) + (c.q ? 1 : 0);
  return (
    <div className="pc-ctrl" data-el="PC-CTRL">
      <span title="1D = today; 5D = last 5 sessions; 1M = last month"><Seg label="Window" value={c.period} set={c.setPeriod} options={PERIODS.map((x) => [x, x] as [Period, string])} /></span>
      <Seg label="Group by" value={c.groupBy} set={c.setGroupBy} options={[["sector", "Sector"], ["industry", "Industry"], ["sub", "Sub-industry"]]} />
      <label className="pc-lab">Colour <select aria-label="Colour by" value={c.colour} onChange={(e) => c.setColour(e.target.value as ColourBy)}>{c.colours.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></label>
      {c.colour === "rank" && <Seg label="Rank change window" value={c.rankWin} set={c.setRankWin} options={[["5D", "5 days"], ["20D", "20 days"]]} />}
      <input className="pc-input" placeholder="find ticker / industry" aria-label="Find a ticker or industry" value={c.q} onChange={(e) => c.setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") c.onFind(); }} />
      <span className="pc-morewrap">
        <button type="button" className="pc-btn" aria-expanded={open} onClick={() => setOpen(!open)} data-el="PC-MOREBTN">More filters{on ? ` (${on})` : ""} {open ? "▴" : "▾"}</button>
        {open && <div className="pc-pop" role="dialog" aria-label="More filters" data-el="PC-POP">
          <label>Theme <select aria-label="Theme filter" value={c.theme} onChange={(e) => c.setTheme(e.target.value)}><option value="">all themes</option>{c.themes.map((n) => <option key={n} value={n}>{n}</option>)}</select></label>
          <label>Stocks <select aria-label="Universe" value={c.universe} onChange={(e) => c.setUniverse(e.target.value as "all" | "ipo")}><option value="all">all stocks</option><option value="ipo">recent IPOs (1Y)</option></select></label>
          <label>Money traded <select aria-label="Minimum traded value" value={c.liq} onChange={(e) => c.setLiq(+e.target.value)}>{c.liqs.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select></label>
          {c.liq > 0 && <span className="pc-row">Below the minimum: <Seg label="Below the minimum" value={c.liqMode} set={c.setLiqMode} options={[["dim", "dim"], ["hide", "hide"]]} /></span>}
          {on > 0 && <button type="button" className="pc-btn" onClick={c.reset}>Reset filters</button>}
        </div>}
      </span>
      <span className="pc-scope" data-el="PC-SCOPE" data-share="label">all states (no per-mood data yet)</span>
    </div>
  );
}

/* ---------- 1 · treemap in the clean palette: area = money, colour = the chosen measure ---------- */
const mixT = (c: string, k: number) => (k <= 0 ? "var(--dc-grey-soft)" : `color-mix(in srgb, var(${c}) ${[0, 24, 46, 72, 100][k]}%, var(--dc-page))`);
function ramp(v: number | null | undefined, span: number): { bg: string; dark: boolean; tone: string } {
  if (v == null) return { bg: "var(--dc-grey-soft)", dark: false, tone: "na" };
  const t = Math.max(-1, Math.min(1, v / span)), k = Math.round(Math.abs(t) * 4);
  return { bg: mixT(t >= 0 ? "--dc-teal" : "--dc-amber", k), dark: k >= 3, tone: k === 0 ? "flat" : t > 0 ? "up" : "dn" };
}
const EDGE_TONE: Record<string, [string, number]> = { EDGE: ["--dc-teal", 4], WAIT: ["--dc-teal", 2], WATCH: ["--dc-teal", 1], NARROW: ["--dc-teal", 1], CHECK: ["--dc-amber", 2], THIN: ["", 0], "NO EDGE": ["", 0] };
const PH_FILL: Record<string, [string, number]> = { "POWERING UP": ["--dc-teal", 4], "TURNING UP": ["--dc-teal", 2], "COOLING OFF": ["--dc-amber", 2], "FALLING BACK": ["--dc-amber", 4] };
function toneOf(p: MapCleanProps, t: Item): { bg: string; dark: boolean; tone: string } {
  const c = p.ctl.colour;
  if (t.kind === "more") return { bg: "var(--dc-panel)", dark: false, tone: "more" };
  if (c === "edge") { const e = t.verdict ? EDGE_TONE[t.verdict] : undefined; return e && e[1] ? { bg: mixT(e[0], e[1]), dark: e[1] >= 3, tone: t.verdict! } : { bg: "var(--dc-grey-soft)", dark: false, tone: t.verdict ?? "none" }; }
  if (c === "reactor") { const v = t.kind === "stock" ? t.reactor : t.surge; const k = v == null ? 0 : t.kind === "stock" ? (v >= 5 ? 3 : v >= 4 ? 2 : v >= 3.15 ? 1 : 0) : v >= 40 ? 3 : v >= 20 ? 2 : v > 0 ? 1 : 0; return { bg: mixT("--dc-ink", k === 3 ? 2 : k === 2 ? 1 : k), dark: k === 3, tone: `s${k}` }; }
  if (c === "phase") { const f = t.pi?.ph ? PH_FILL[t.pi.ph] : undefined; return f ? { bg: mixT(f[0], f[1]), dark: f[1] >= 3, tone: t.pi!.ph! } : { bg: "var(--dc-grey-soft)", dark: false, tone: "none" }; }
  if (c === "rank") return t.pi ? ramp(p.ctl.rankWin === "5D" ? t.pi.rk5 : t.pi.rk20, Math.max(4, Math.round(t.pi.n * (p.ctl.rankWin === "5D" ? 0.12 : 0.25)))) : { bg: "var(--dc-grey-soft)", dark: false, tone: "none" };
  if (c === "flow") return t.kind === "stock" && p.flowOn(t.key) === true ? { bg: mixT("--dc-ink", 3), dark: true, tone: "flow" } : { bg: "var(--dc-grey-soft)", dark: false, tone: "none" };
  return ramp(t.val, p.span);
}
/* text colour on a tile follows the tile's mix level and base colour in CSS (map-clean.css), per theme: a fixed "dark tile = white text"
   rule put white on mid teal in light (3.2:1) and light text on bright teal in dark */
const lvlOf = (bg: string) => { const m = /\) (\d+)%/.exec(bg); return m ? String([0, 24, 46, 72, 100].indexOf(Number(m[1]))) : "0"; };
const baseOf = (bg: string) => (/--dc-(teal|amber|ink)\b/.exec(bg) ?? [])[1] ?? "grey";
const CH = 8;
function fitName(t: Item & Rect): string {
  if (t.kind === "more") return t.label.length * CH + 16 <= t.w ? t.label : `+${t.n}`.length * CH + 12 <= t.w ? `+${t.n}` : "";
  /* every box that fits three letters gets a name (mid-size boxes were blank until hovered); the full name is in the hover */
  if (t.w < 30 || t.h < 20) return "";
  const s = `${t.val == null ? "" : t.val > 0 ? "▲ " : t.val < 0 ? "▼ " : ""}${t.label}`, fit = Math.floor((t.w - 14) / CH);
  if (fit >= s.length) return s;
  const base = fit - 1 >= 10 ? s : t.label;   // a short box drops the arrow (its colour already says up or down)
  return fit >= 3 ? `${base.slice(0, fit - 1)}…` : "";
}

function Treemap({ p }: { p: MapCleanProps }) {
  const [hov, setHov] = useState<{ t: Item; x: number; y: number } | null>(null);
  const tiles = p.view.blocks.flatMap((b) => b.tiles);
  const showHead = (b: CleanBlock) => p.lvl.kind === "all" && !p.small;
  return (
    <div className="pc-tmwrap" ref={p.colRef}>
      <div className="pc-tm" data-el="PC-TM" style={{ width: p.W, height: p.H }} onMouseLeave={() => setHov(null)}>
        {p.view.blocks.map((b) => {
          const value = p.bandValue(b), f = showHead(b) ? fitBand(b.title, b.sub, value, b.rect.w - 6) : { title: b.title, sub: b.sub, value };
          const tw = p.tailwind(b), headH = p.lvl.kind === "all" && !p.small ? (b.thin ? 16 : 22) : 22;
          return (
            <div key={b.title} data-share="label" className={`pc-blk${b.thin ? " is-thin" : ""}`} data-el="PC-BLOCK" data-block={b.title} data-ret={b.ret ?? ""} style={{ left: b.rect.x, top: b.rect.y, width: b.rect.w, height: b.rect.h }}>
              <div className="pc-bh" style={{ height: headH }} title={p.headTitle(b)} data-head-title={p.headTitle(b)}>
                {b.onHead ? <button type="button" className="pc-bt" data-group-btn={b.title} onClick={b.onHead}>{f.title}</button> : <b className="pc-bt">{f.title}</b>}
                {f.sub && <span className="pc-bs">{f.sub}</span>}
                {f.value && b.ret != null && <span className={`pc-bv ${(b.ret ?? 0) >= 0 ? "is-up" : "is-dn"}`}>{f.value}</span>}
                {tw && <span className="pc-tw" data-el="PC-TAILWIND" data-seg={tw.seg ?? ""} title={`${RD_EXPLAIN.tailwind}\n\n${tw.why ?? "no reading"}`} aria-label={`tailwind ${tw.seg ?? "none"} of 5`}>tailwind {[0, 1, 2, 3, 4].map((k) => <i key={k} className={tw.seg != null && k < tw.seg ? "is-on" : ""} />)}</span>}
                {(p.lvl.kind === "industry" || (p.lvl.kind === "sub" && b.onHead)) && <button type="button" className="pc-open" onClick={b.onHead}>Open the {p.lvl.kind === "sub" ? "theme" : "industry"} panel ›</button>}
              </div>
            </div>);
        })}
        {tiles.map((t) => {
          const tn = toneOf(p, t), nm = fitName(t), fig0 = t.kind !== "more" && nm && t.h >= 44 ? p.figure(t) : "", fig = fig0 && fig0.length * 7.6 + 16 <= t.w ? fig0 : "", br = t.kind !== "stock" && t.kind !== "more" ? p.breadthOf(t) : null;
          const one = !!(t.pi as { one?: unknown } | undefined)?.one;
          return (
            <button type="button" key={t.key} data-share="label" data-lvl={lvlOf(tn.bg)} data-base={baseOf(tn.bg)} className={`pc-tile is-${t.kind}${tn.dark ? " is-dark" : ""}${p.dimOf(t) ? " is-dim" : ""}${one ? " is-one" : ""}`} data-key={t.key} data-kind={t.kind} data-label={t.label} data-v={t.v.toFixed(3)} data-val={t.val ?? ""} data-tone={tn.tone} data-up={br?.up ?? ""} data-members={br?.n ?? ""} data-more={t.kind === "more" ? (t.members ?? []).map((m) => m.key).join("|") : undefined}
              style={{ left: t.x + 1, top: t.y + 1, width: Math.max(0, t.w - 2), height: Math.max(0, t.h - 2), background: tn.bg }}
              aria-label={`${t.label} ${t.kind === "more" ? "" : fmtPct(t.ret[p.ctl.period] ?? null, 1)}`} onClick={() => { setHov(null); p.openItem(t); }}
              onMouseMove={(e) => { const r = (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect(); setHov({ t, x: e.clientX - r.left, y: e.clientY - r.top }); }}>
              {nm && <span className="pc-tn">{nm}</span>}
              {fig && <span className="pc-tv">{fig}</span>}
              {br && br.n > 0 && t.w >= 24 && <i className="pc-ul" title={`${br.up} of ${br.n} members up (${Math.round((100 * br.up) / br.n)}%)`}><b style={{ width: `${Math.round((100 * br.up) / br.n)}%` }} /></i>}
            </button>);
        })}
        {hov && <Tip p={p} it={hov.t} x={hov.x} y={hov.y} />}
      </div>
      <Key p={p} />
    </div>
  );
}

function Key({ p }: { p: MapCleanProps }) {
  const c = p.ctl.colour, win = windowPhrase(p.ctl.period), sw = (bg: string) => <i style={{ background: bg }} />;
  const scale = (lo: string, hi: string, w: string) => <span className="pc-ramp">{[-4, -3, -2, -1, 0, 1, 2, 3, 4].map((k) => <i key={k} style={{ background: k === 0 ? "var(--dc-grey-soft)" : mixT(k > 0 ? "--dc-teal" : "--dc-amber", Math.abs(k)) }} />)}<span>{`${lo} … ${hi}${w ? ` ${w}` : ""}`}</span></span>;
  return (
    <div className="dc-legend pc-key" data-el="PC-KEY">
      {c === "ret" || c === "rel" ? <span data-el="PC-RAMP">{c === "rel" ? "return minus the Nifty 500" : "money-weighted return"} {win}: {scale(`−${p.span}%`, `+${p.span}%`, win)}</span>
        : c === "rank" ? <span>places moved in the ranking over {p.ctl.rankWin === "5D" ? "5 days" : "20 days"}: {scale("fell", "climbed", "")}</span>
        : c === "phase" ? <>{Object.keys(PH_FILL).map((k) => <span key={k} title={`${k}: ${PHASES[k]?.sub ?? ""}`}>{sw(mixT(PH_FILL[k]![0], PH_FILL[k]![1]))}{mapPhaseWord(k)}</span>)}<span>{sw("var(--dc-grey-soft)")}under 4 stocks, no phase</span></>
        : c === "edge" ? <>{(["EDGE", "WAIT", "WATCH", "CHECK", "NO EDGE", "THIN"] as const).map((v) => { const e = EDGE_TONE[v]!; return <span key={v} title={mapEdgeWord(v).hover}>{sw(e[1] ? mixT(e[0], e[1]) : "var(--dc-grey-soft)")}{mapEdgeWord(v).body}</span>; })}</>
        : c === "reactor" ? <>stocks surging today: {MAP_REACTOR_CHIPS.map(([t], i) => <span key={t}>{sw(i ? mixT("--dc-ink", i === 3 ? 2 : i) : "var(--dc-grey-soft)")}{t}</span>)}</>
        : <span>{sw(mixT("--dc-ink", 3))}{p.flowReady ? "stock boxes with funds or promoters buying (being tested)" : "structure.json not served yet"}</span>}
      <span><i className="pc-k-more" />+N more = small groups folded together, click to open</span>
      <span><i className="pc-k-one" />dashed edge = one stock made most of the move (20 sessions)</span>
      <span><i className="pc-k-ul" />bar at the bottom = share of its stocks up {win}</span>
    </div>
  );
}

function Tip({ p, it, x, y }: { p: MapCleanProps; it: Item; x: number; y: number }) {
  const per = p.ctl.period, win = windowPhrase(per);
  const left = x > p.W - 320 ? Math.max(0, x - 316) : x + 16, top = Math.min(y + 14, Math.max(0, p.H - 200));
  const rel = it.ret[per] != null && p.mkt[per] != null ? it.ret[per]! - p.mkt[per]! : null;
  return (
    <div className="pc-tip" style={{ left, top }} data-el="PC-TIP">
      <b>{it.label}</b>{it.parent && it.kind !== "more" && <em>{it.parent}</em>}
      {it.kind === "more" ? <p>{it.n} boxes too small to draw — click to open them</p> : <>
        <span className="pc-tip-w">{PERIODS.map((q) => <span key={q} className={q === per ? "is-on" : ""}><small>{q}</small><b className={(it.ret[q] ?? 0) > 0 ? "is-up" : (it.ret[q] ?? 0) < 0 ? "is-dn" : ""}>{it.ret[q] == null ? "—" : `${it.ret[q]! > 0 ? "+" : ""}${it.ret[q]!.toFixed(1)}`}</b></span>)}</span>
        <p>{p.cr(it.v)} a day · vs Nifty 500 {win} {fmtPct(rel, 1)} · {it.kind === "stock" ? `volume surge score ${it.reactor != null ? it.reactor.toFixed(1) : "—"} today` : `${it.surge ?? 0}% surging today${it.top ? ` · busiest ${it.top}` : ""}`}{it.n ? ` · ${it.n} stocks` : ""}</p>
        {it.verdict && <p>edge engine: {edgeVerdictWord(it.verdict).body || it.verdict}</p>}
        {it.pi?.few && <p>under 4 stocks, no phase</p>}
        {it.pi?.ph && <p>phase: <b>{mapPhaseWord(it.pi.ph)}</b> — {PHASES[it.pi.ph]?.sub}{it.pi.phWk && it.pi.phWk !== it.pi.ph ? ` · was ${mapPhaseWord(it.pi.phWk)} a week ago` : ""}</p>}
        {it.pi && <p>rank #{it.pi.rk} of {it.pi.n} · {it.pi.rk5 >= 0 ? "▲" : "▼"}{Math.abs(it.pi.rk5)} in 5 days · {it.pi.rk20 >= 0 ? "▲" : "▼"}{Math.abs(it.pi.rk20)} in 20 days</p>}
        {it.pi?.warn && <p className="is-warn">{WARN_WORDS[it.pi.warn]}</p>}
        {it.pi?.div && <p className="is-warn">{DIV_WORDS[it.pi.div]}</p>}
        {it.pi?.one && <p className="is-warn">One-stock move: {it.pi.one[0]} made {Math.round(it.pi.one[1] * 100)}% of the gains (20 sessions)</p>}
      </>}
    </div>
  );
}

/* ---------- 2 · rotation quadrant: x = 20-session lead, y = 5-session lead, 3-session trail, size = money ---------- */
type Box = { x: number; y: number; w: number; h: number };
const overlap = (a: Box, b: Box) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
function Rotation({ rows, money, moodOf, small, onOpen }: { rows: SectorStrip[]; money: Map<string, number>; moodOf: (d: string) => Mood | null; small: boolean; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(700);
  const H = small ? 320 : 380, LCH = 7, LH = 15;
  const pts = useMemo(() => rows.filter((r) => r.rel20 != null && r.rel5 != null), [rows]);
  const geo = useMemo(() => {
    if (!W || !pts.length) return null;
    const P = { l: 12, r: 12, t: 26, b: 26 };
    const xs = pts.flatMap((r) => [r.rel20!, ...r.tail.map((t) => t.x)]), ys = pts.flatMap((r) => [r.rel5!, ...r.tail.map((t) => t.y)]);
    const pad = (lo: number, hi: number) => { const s = Math.max(1, hi - lo) * 0.08; return [lo - s, hi + s] as const; };
    const [x0, x1] = pad(Math.min(0, ...xs), Math.max(0, ...xs)), [y0, y1] = pad(Math.min(0, ...ys), Math.max(0, ...ys));
    const X = (v: number) => P.l + ((v - x0) / (x1 - x0)) * (W - P.l - P.r), Y = (v: number) => P.t + ((y1 - v) / (y1 - y0)) * (H - P.t - P.b);
    const vmax = Math.max(1, ...pts.map((r) => money.get(r.sector) ?? 0));
    const R = (s: string) => 4 + 11 * Math.sqrt((money.get(s) ?? 0) / vmax);
    const dots = pts.map((r) => ({ r, cx: X(r.rel20!), cy: Y(r.rel5!), rad: R(r.sector) }));
    const obst: Box[] = dots.map((d) => ({ x: d.cx - d.rad, y: d.cy - d.rad, w: d.rad * 2, h: d.rad * 2 }));
    const placed: Box[] = []; const labels = new Map<string, { x: number; y: number; anchor: "start" | "end" | "middle" }>();
    for (const d of [...dots].sort((a, b) => b.rad - a.rad)) {
      const t = shortSector(d.r.sector), w = t.length * LCH + 2, g = d.rad + 3;
      const cand: { x: number; y: number; anchor: "start" | "end" | "middle"; bx: number }[] = [
        { x: d.cx + g, y: d.cy + 4, anchor: "start", bx: d.cx + g }, { x: d.cx - g, y: d.cy + 4, anchor: "end", bx: d.cx - g - w },
        { x: d.cx, y: d.cy - g - 2, anchor: "middle", bx: d.cx - w / 2 }, { x: d.cx, y: d.cy + g + 11, anchor: "middle", bx: d.cx - w / 2 },
        { x: d.cx + g - 2, y: d.cy - g + 1, anchor: "start", bx: d.cx + g - 2 }, { x: d.cx + g - 2, y: d.cy + g + 9, anchor: "start", bx: d.cx + g - 2 },
        { x: d.cx - g + 2, y: d.cy - g + 1, anchor: "end", bx: d.cx - g + 2 - w }, { x: d.cx - g + 2, y: d.cy + g + 9, anchor: "end", bx: d.cx - g + 2 - w },
        { x: d.cx + g, y: d.cy + 18, anchor: "start", bx: d.cx + g }, { x: d.cx - g, y: d.cy - 10, anchor: "end", bx: d.cx - g - w },
      ];
      let best = cand[0]!, score = Infinity;
      for (const c of cand) {
        const b: Box = { x: c.bx, y: c.y - 11, w, h: LH };
        const out = (b.x < 0 ? -b.x : 0) + (b.x + b.w > W ? b.x + b.w - W : 0) + (b.y < 0 ? -b.y : 0) + (b.y + b.h > H ? b.y + b.h - H : 0);
        const s = out * 60 + [...placed, ...obst].reduce((a, o) => (o.x === d.cx - d.rad && o.y === d.cy - d.rad ? a : a + overlap(b, o)), 0);
        if (s < score) { score = s; best = c; if (s === 0) break; }
      }
      placed.push({ x: best.bx, y: best.y - 11, w, h: LH }); labels.set(d.r.sector, { x: best.x, y: best.y, anchor: best.anchor });
    }
    return { X, Y, P, dots, labels };
  }, [W, H, pts, money]);
  if (!rows.length) return <p className="dc-empty" data-el="PC-ROT">Sector history not in the edge file yet.</p>;
  const d20 = rows[0]!.dates;
  return (
    <div className="pc-rot" data-el="PC-ROT" data-tails={rows.some((r) => r.tail.length >= 2) ? String(TAIL_N) : "0"}>
      <div className="pc-rmood" data-el="PC-RMOOD"><span className="pc-rm">{d20.map((x) => { const m = moodOf(x); return <i key={x} data-mood={m ?? "none"} className={`is-${m ?? "none"}`} title={`${x}: ${m ?? "mood not recorded"}`} />; })}</span><span>market mood, these 20 sessions</span></div>
      <div ref={ref} className="pc-rplot" style={{ height: H }}>
        {geo && (() => { const zx = geo.X(0), zy = geo.Y(0), L = geo.P.l, T = geo.P.t, Rr = W - geo.P.r, B = H - geo.P.b; return (
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Sector rotation: ${pts.map((r) => `${r.sector} ${QUAD_WORD[quadOf(r.rel20!, r.rel5!)]}`).join(", ")}`}>
            <rect className="pc-q is-new" x={L} y={T} width={Math.max(0, zx - L)} height={Math.max(0, zy - T)} rx={6} /><rect className="pc-q is-lead" x={zx} y={T} width={Math.max(0, Rr - zx)} height={Math.max(0, zy - T)} rx={6} />
            <rect className="pc-q is-lag" x={L} y={zy} width={Math.max(0, zx - L)} height={Math.max(0, B - zy)} rx={6} /><rect className="pc-q is-fade" x={zx} y={zy} width={Math.max(0, Rr - zx)} height={Math.max(0, B - zy)} rx={6} />
            <line className="pc-axis" x1={L} x2={Rr} y1={zy} y2={zy} /><line className="pc-axis" x1={zx} x2={zx} y1={T} y2={B} />
            {([["new", L, T - 8, "start"], ["lead", Rr, T - 8, "end"], ["lag", L, H - 8, "start"], ["fade", Rr, H - 8, "end"]] as const).map(([q, x, y, a]) => <text key={q} className={`pc-qn is-${q}`} x={x} y={y} textAnchor={a} data-quad-name={q}><title>{QUAD_GLOSS[q]}</title>{QUAD_WORD[q]}</text>)}
            {geo.dots.map(({ r }) => { if (r.tail.length < 2) return null; const tp = r.tail.map((t) => [geo.X(t.x), geo.Y(t.y)] as const); const q = quadOf(r.rel20!, r.rel5!);
              return <g key={"t" + r.sector} className={`pc-trail is-${q}`} aria-hidden="true"><polyline points={tp.map(([a, b]) => `${a.toFixed(1)},${b.toFixed(1)}`).join(" ")} />{tp.slice(0, -1).map(([a, b], i) => <circle key={i} cx={a} cy={b} r={1.8 + i * 0.5} />)}</g>; })}
            {geo.dots.map(({ r, cx, cy, rad }) => { const q = quadOf(r.rel20!, r.rel5!); const cr = money.get(r.sector);
              const title = `${r.sector} (${r.n} stocks on the map${cr != null ? `, ₹${Math.round(cr).toLocaleString("en-IN")} Cr a day` : ""}): ${QUAD_WORD[q]}. Lead over the Nifty 500: ${sg(r.rel20)} points over 20 sessions, ${sg(r.rel5)} over 5 sessions. Today vs the index: ${sg(r.today, 2)} points (sector return minus the Nifty 500; the map's "today" is the plain return). Tail: ${r.tail.map((t) => `${t.date} (${sg(t.x)}, ${sg(t.y)})`).join(" → ") || "no history"}. edge.json idx.sectors, money-weighted.${r.small ? " Fewer than 5 stocks: not ranked." : ""}`;
              return (
                <g key={r.sector} className={`pc-rdot is-${q}${r.small ? " is-small" : ""}`} data-sector={r.sector} data-x={r.rel20!.toFixed(3)} data-y={r.rel5!.toFixed(3)} data-quad={q} data-tail={r.tail.length} data-unranked={r.small ? "true" : "false"}
                  role="button" tabIndex={0} onClick={() => onOpen(r.sector)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(r.sector); } }}>
                  <title>{title}</title><circle cx={cx} cy={cy} r={rad} />
                </g>);
            })}
            <g>{geo.dots.map(({ r }) => { const lb = geo.labels.get(r.sector)!; return <text key={"l" + r.sector} x={lb.x} y={lb.y} textAnchor={lb.anchor} className="pc-rlab" data-share="label" role="button" tabIndex={0} data-label-for={r.sector} data-group-btn={r.sector} onClick={() => onOpen(r.sector)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(r.sector); } }}>{shortSector(r.sector)}</text>; })}</g>
          </svg>); })()}
      </div>
      <p className="dc-legend pc-key"><span><i className="is-teal" />ahead of the index over 20 sessions</span><span><i className="is-amber" />behind</span><span><i className="pc-k-trail" />trail = where it sat over the last {TAIL_N} sessions</span><span>hollow = under 5 stocks, not ranked · click a sector to open it in the map</span></p>
    </div>
  );
}

/* ---------- 3 · rank slope lines: 20 sessions ago → 5 ago → now, #1 at the top ---------- */
function Slopes({ rows, N, onOpen }: { rows: Slope[]; N: number; onOpen: (n: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(480);
  if (!rows.length) return <p className="dc-empty" data-el="PC-SLOPE">No industry has a 20-session rank history yet.</p>;
  const H = 330, T = 22, B = 30, narrow = W < 460, nameW = narrow ? Math.round(W * 0.6) : Math.min(230, Math.max(130, W * 0.46)), L = 40, R = W - nameW - 8, maxC = Math.max(10, Math.floor((nameW - 18) / 7) - (narrow ? 4 : 8));
  const Y = (r: number) => T + ((r - 1) / Math.max(1, N - 1)) * (H - T - B), X: [number, number, number] = [L, L + (R - L) * 0.62, R];
  const spread = (ys: { k: string; y: number }[], gap: number) => { const s = [...ys].sort((a, b) => a.y - b.y); for (let i = 1; i < s.length; i++) if (s[i]!.y - s[i - 1]!.y < gap) s[i]!.y = s[i - 1]!.y + gap; const over = s.length ? s[s.length - 1]!.y - (H - B + 4) : 0; if (over > 0) for (const x of s) x.y -= over; return new Map(s.map((x) => [x.k, x.y])); };
  const rY = spread(rows.map((r) => ({ k: r.name, y: Y(r.now) })), 17), lY = spread(rows.map((r) => ({ k: r.name, y: Y(r.from) })), 15);
  return (
    <div className="pc-slope" data-el="PC-SLOPE" data-n={N} ref={ref}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Industry rank 20 sessions ago, 5 sessions ago and now">
        <rect x={L} y={T} width={Math.max(0, R - L)} height={Math.max(0, Y(Math.max(1, Math.round(N * 0.25))) - T)} className="pc-sl-top" rx={4} />
        {X.map((x, i) => <g key={i}><line x1={x} x2={x} y1={T - 4} y2={H - B} className="pc-sl-ax" /><text x={x} y={H - 10} textAnchor="middle" className="pc-tick">{[narrow ? "20 ago" : "20 sessions ago", "5 ago", "now"][i]}</text></g>)}
        <text x={L - 6} y={T + 4} textAnchor="end" className="pc-tick">#1</text><text x={L - 6} y={H - B + 4} textAnchor="end" className="pc-tick">#{N}</text>
        <text x={L + 4} y={T - 8} className="pc-tick">strongest at the top</text>
        {rows.map((r) => {
          const up = r.climb >= 0, ly = lY.get(r.name)!, ry = rY.get(r.name)!;
          return (
            <g key={r.name} className={`pc-sl ${up ? "is-up" : "is-dn"}${r.isNew ? " is-new" : ""}`} data-ind={r.name} data-from={r.from} data-mid={r.mid} data-now={r.now} data-climb={r.climb} data-new={r.isNew ? "1" : ""}>
              <title>{`${r.name}: rank ${r.from} twenty sessions ago, ${r.mid} five sessions ago, ${r.now} now (of ${N}; 1 = strongest 3-month strength)${r.verdict ? ` · edge engine: ${r.verdict}` : ""}`}</title>
              <polyline points={`${X[0]},${Y(r.from)} ${X[1]},${Y(r.mid)} ${X[2]},${Y(r.now)}`} />
              <circle cx={X[0]} cy={Y(r.from)} r={3} className="is-from" /><circle cx={X[1]} cy={Y(r.mid)} r={3} className="is-mid" /><circle cx={X[2]} cy={Y(r.now)} r={4.5} className="is-now" />
              <text x={L - 6} y={ly + 4} textAnchor="end" className="pc-tick">#{r.from}</text>
              {Math.abs(ry - Y(r.now)) > 2 && <line x1={X[2] + 5} x2={X[2] + 12} y1={Y(r.now)} y2={ry} className="pc-sl-lead" />}
              <text x={X[2] + 14} y={ry + 4} className="pc-sl-name" data-share="label" role="button" tabIndex={0} data-group-btn={r.name} onClick={() => onOpen(r.name)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(r.name); } }}>
                <tspan className="pc-sl-c">{r.climb > 0 ? "▲" : r.climb < 0 ? "▼" : ""}{Math.abs(r.climb)}{r.isNew ? " new" : ""}</tspan> {r.name.length > maxC ? `${r.name.slice(0, maxC - 1)}…` : r.name}{!narrow && <tspan className="pc-sl-r"> #{r.now}</tspan>}
              </text>
            </g>);
        })}
      </svg>
      <p className="dc-legend pc-key"><span><i className="is-teal" />climbed</span><span><i className="pc-k-new" />new = most of the climb in the last 5 sessions</span><span>shaded = top quarter of the ranking · click a name to open its panel</span></p>
    </div>
  );
}

/* ---------- 4 · what changed this week: phase counts a week ago vs now, the change as diverging bars, every move ---------- */
function Phases({ shift, onOpen }: { shift: MapCleanProps["shift"]; onOpen: (m: PhaseMove) => void }) {
  const [all, setAll] = useState(false);
  if (!shift.total) return <p className="dc-empty" data-el="PC-PH">No phase history for industries yet.</p>;
  const bar = (c: Record<string, number>, when: "wk" | "now", label: string) => (
    <div className="pc-prow" data-when={when}>
      <span className="pc-plab">{label}</span>
      <span className="pc-pbar">{PHASE_ORDER.map((ph) => c[ph]! > 0 && <i key={ph} data-phase={ph} data-count={c[ph]} className={PH_TONE[ph]} style={{ flexGrow: c[ph] }} title={`${mapPhaseWord(ph)}: ${c[ph]} of ${shift.total} industries ${when === "wk" ? "a week ago" : "now"}`}>{c[ph]}</i>)}</span>
    </div>);
  const ch = PHASE_ORDER.map((ph) => ({ ph, d: shift.now[ph]! - shift.wk[ph]! })).sort((a, b) => b.d - a.d);
  const dm = Math.max(1, ...ch.map((x) => Math.abs(x.d)));
  const face = all ? shift.moves : shift.moves.slice(0, 8);
  return (
    <div className="pc-ph" data-el="PC-PH" data-total={shift.total}>
      <div className="pc-ph-l">
        <h3 className="pc-h3">Industries by phase</h3>
        {bar(shift.wk, "wk", "a week ago")}
        {bar(shift.now, "now", "now")}
        <p className="dc-legend pc-pkey">{PHASE_ORDER.map((ph) => <span key={ph} title={PHASES[ph]?.sub} data-share="label"><i className={PH_TONE[ph]} />{mapPhaseWord(ph)}</span>)}</p>
        <h3 className="pc-h3 pc-mt">Change over the week, most gained first</h3>
        <div className="pc-div" data-el="PC-PH-CHANGE">
          {ch.map(({ ph, d }) => (
            <div key={ph} className="pc-drow" data-phase={ph} data-change={d}>
              <span data-share="label">{mapPhaseWord(ph)}</span>
              <span className="pc-dtrack"><i className="pc-dzero" />{d !== 0 && <i className={`pc-dbar ${PH_TONE[ph]}`} style={d > 0 ? { left: "50%", width: `${(d / dm) * 48}%` } : { right: "50%", width: `${(-d / dm) * 48}%` }} />}</span>
              <b>{d > 0 ? `+${d}` : d < 0 ? `−${-d}` : "0"}</b>
            </div>))}
        </div>
      </div>
      <div className="pc-ph-r">
        <h3 className="pc-h3">Groups that changed phase this week ({shift.moves.length})</h3>
        {shift.moves.length ? <ol className="pc-moves" data-el="PC-MOVES">
          {face.map((m) => (
            <li key={m.kind + m.name} className="pc-move" data-move={m.up ? "up" : "down"} data-name={m.name} data-kind={m.kind} title={`${m.name} (${m.kind}): ${mapPhaseWord(m.from)} a week ago, ${mapPhaseWord(m.to)} now`}>
              <span className="pc-sw" aria-hidden="true"><i className={PH_TONE[m.from]} /><b>→</b><i className={PH_TONE[m.to]} /></span>
              <button type="button" className="pc-mname" data-share="label" data-group-btn={m.name} onClick={() => onOpen(m)}>{m.name}{m.kind === "sector" ? " (sector)" : ""}</button>
              <em className={m.up ? "is-up" : "is-dn"} data-dir={m.up ? "up" : "down"} data-share="label">{m.up ? "▲ rose to" : "▼ slipped to"} {mapPhaseWord(m.to)}</em>
            </li>))}
        </ol> : <p className="dc-empty">No group changed phase this week.</p>}
        {shift.moves.length > 8 && <button type="button" className="dc-ghost" onClick={() => setAll(!all)}>{all ? "show fewer" : `show all ${shift.moves.length}`}</button>}
      </div>
    </div>
  );
}
