/* RADAR (W7-D): what is moving and who is behind it. Seismograph (lieflat F10 dot heat: groups x last 30 sessions), lifecycle board (G21 rank strip by state),
   lens switch, and the traded-value treemap coloured by how unusual the activity is against each group's own normal. Source: cluster_radar.json. */
import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent } from "react";
import { formatMaturityWord } from "@/lib/finetune";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { nothingProven } from "@/lib/featureRegistry";
import { radarStatusWord, radarLensTip } from "@/lib/plain";
import { StockPanel } from "@/components/stock/StockPanel";
import { useRadar, stateWord, STATE_ORDER, type RGroup } from "@/lib/radar";
import { plainName } from "@/lib/stories";
import { squarify } from "../map/MapScreen";
import { ChartCard, LfChart } from "@/components/lieflat/core";
import { F10DotHeat } from "@/components/lieflat/F10DotHeat";
import { G21RankStrip, type RankItem } from "@/components/lieflat/G21RankStrip";
import { F13NestedTreemap } from "@/components/lieflat/F13NestedTreemap";
import { ThemeTells } from "./ThemeTells";
import { HeatStrip, useHoverGroup, useHoverPublisher, type HeatRow } from "@/components/viz";
import { EngineFilterPill, useEngFilter } from "@/components/pe/PeLinks";
import { GroupConstellationPanel } from "./GroupConstellation";
import { up20OnDates, type Up20 } from "@/lib/up20";
import { RadarRRG } from "./RadarRRG";
import { TickInline } from "@/components/lieflat/F5TickRows";
import { RadarClean } from "./RadarClean";
import type { Slice } from "@/lib/todaySlice";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "../command/command.css";
import "./radar.css";

const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dmon = (d: string) => `${Number(d.slice(8, 10))} ${MON[Number(d.slice(5, 7)) - 1]}`;
export type Lens = "sub" | "super" | "emergent" | "industry" | "micro" | "illiquid";
export const LENSES: [Lens, string, string][] = [["sub", "Sub-industry", "The 87 ranked sub-industries (5+ liquid stocks)"], ["super", "Theme", "Hand-made super-themes (config/super_themes.json)"], ["emergent", "Data-found", "Clusters found from the data, across the taxonomy"], ["industry", "Industry", "The industry level"], ["micro", "Micro", "Groups under 5 stocks: shown, never ranked"], ["illiquid", "Illiquid", "Groups whose big movers trade under Rs 1 Cr a day: not scored"]];

/* Seismograph: lieflat F10 Dot Heat (groups x last 30 sessions, dot area = how unusual, a tiny dot = normal or quieter, one dashed ring = the biggest spike, ink frame = moving together).
   The names and state chips stay as HTML beside it so every row is still a button. */
/* Seismograph, NEW view (RD2): group x last 20 sessions as a heat strip. Cells = % of members up, which needs groups.*.up20 (not in the data yet), so they stay hatched.
   The group activity is drawn as a dot where it is 2 or more; the biggest spike is ringed and dated. Rows link to the lifecycle board through the hover bus (M2). */
function SeismographHeat({ rows, dates, hist, sel, onSel, up20 }: { rows: RGroup[]; dates: string[]; hist: Record<string, { score: (number | null)[] }>; sel: string | null; onSel: (id: string) => void; up20: Map<string, Up20> }) {
  const N = 20, d0 = Math.max(0, dates.length - N), D = dates.slice(d0);
  const bus = useHoverGroup(), publish = useHoverPublisher();
  const [sortBy, setSortBy] = useState<"together" | "rank">("together");
  /* per group: stocks-up share on each of the 20 sessions (null = that session absent for this group) */
  const cellsOf = (g: RGroup) => up20OnDates(up20.get(g.name), D);
  const together5 = (g: RGroup) => { const c = (cellsOf(g) ?? []).slice(-5).filter((v): v is number => v != null); return c.length ? c.reduce((a, b) => a + b, 0) / c.length : -1; };
  const ordered = sortBy === "together" ? [...rows].sort((a, b) => together5(b) - together5(a)) : rows;
  let pk: { id: string; j: number; v: number } | null = null;
  rows.forEach((g) => (hist[g.id]?.score ?? []).slice(d0).forEach((v, j) => { if (v != null && (!pk || v > pk.v)) pk = { id: g.id, j, v }; }));
  const peak = pk as { id: string; j: number; v: number } | null;
  const heat: HeatRow[] = ordered.map((g) => ({
    key: g.id, label: plainName(g.name), cells: cellsOf(g), count: g.n, selected: sel === g.id, highlight: bus.groupId === g.id,
    title: `${plainName(g.name)}: ${stateWord(g.state).word}. Score ${g.score}.`, end: <span className="cm-na">{stateWord(g.state).word}</span>,
    onOpen: () => onSel(g.id), onHover: (on) => publish(on ? g.id : null, on ? g.members : []),
  }));
  const moving = rows.filter((g) => g.state === "ACTIVE" || g.state === "EMERGING").length;
  const title = peak ? `${moving} of the top ${rows.length} groups are moving together; the biggest spike was ${plainName(rows.find((g) => g.id === peak!.id)?.name ?? "")} on ${dmon(D[peak.j]!)}` : "No unusual activity in the top groups";
  return (
    <ChartCard id="RD2" title={title} sub="cell = % of members up that session · underline = a run of 3+ sessions together · dot = group activity 2 or more · ringed dot = biggest spike · last 20 sessions" src={`Heat strip · cluster radar · ${D[D.length - 1] ?? ""}`}>
      <div className="rd-sort" role="group" aria-label="Sort groups"><span>Sort</span><span className={"viz-seg-opt" + (sortBy === "together" ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={sortBy === "together"} onClick={() => setSortBy("together")}>together in last 5</span><span className={"viz-seg-opt" + (sortBy === "rank" ? " is-selected" : "")} role="button" tabIndex={0} aria-pressed={sortBy === "rank"} onClick={() => setSortBy("rank")}>rank today</span></div>
      <HeatStrip rows={heat} dates={D} mode="share" sortLabel={sortBy === "together" ? "Sorted by mean stocks-up share over the last 5 sessions" : "Sorted by rank today"} ariaLabel="Group heat strip, last 20 sessions" labelW={190} cellW={16}
        cellMark={(r, i) => {
          const v = hist[r.key]?.score?.[d0 + i] ?? null;
          if (v == null || v < 2) return null;
          const isPeak = !!peak && peak.id === r.key && peak.j === i;
          /* the spike date is in the caption and the hover card; an in-strip label sat on the next cell, so the dot carries only its title */
          return <span className={"viz-hs-dot" + (isPeak ? " is-peak" : "")} title={`${dmon(D[i] ?? "")}: group activity ${v.toFixed(1)}`} />;
        }} />
    </ChartCard>
  );
}

/* Seismograph (UX brief 7): the group constellation is the picture; the day-by-day heat strip is a drawer; DOT HEAT is LAB > Retired (no toggle on the face). */
function Seismograph() {
  return (
    <div className="rd-viz">
      <GroupConstellationPanel compact />
      <div className="rd-legend-line" title="Play replays the last 20 sessions. Trails show where a group came from.">green = rising · rust = falling · size = members</div>
    </div>
  );
}

export function SeismographClassic({ rows, dates, hist, sel, onSel }: { rows: RGroup[]; dates: string[]; hist: Record<string, { score: (number | null)[] }>; sel: string | null; onSel: (id: string) => void }) {
  const N = 30, d0 = Math.max(0, dates.length - N), D = dates.slice(d0), rh = 24;
  const heat = rows.map((g) => ({ key: g.id, values: (hist[g.id]?.score ?? []).slice(d0), frame: g.state === "ACTIVE" || g.state === "EMERGING" }));
  const labels: Record<number, string> = {}; [0, 5, 10, 15, 20, 25, D.length - 1].forEach((j) => { if (D[j]) labels[j] = dmon(D[j]!); });
  let pk: { g: RGroup; j: number; v: number } | null = null; rows.forEach((g, i) => heat[i]!.values.forEach((v, j) => { if (v != null && (!pk || v > pk.v)) pk = { g, j, v }; }));
  const moving = rows.filter((g) => g.state === "ACTIVE" || g.state === "EMERGING").length;
  const peak = pk as { g: RGroup; j: number; v: number } | null;
  const title = peak ? `${moving} of the top ${rows.length} groups are moving together; the biggest spike was ${plainName(peak.g.name)} on ${dmon(D[peak.j]!)}` : "No unusual activity in the top groups";
  return (
    <ChartCard id="F10" title={title} sub="dot area = how unusual · tiny dot = normal or quieter · dashed ring = biggest spike · ink frame = moving together · last 30 sessions" src={`Dot heat · cluster radar · ${D[D.length - 1] ?? ""}`}>
      <div className="rd-seis">
        <div className="rd-seis-names">
          {rows.map((g) => { const sw = stateWord(g.state); const isQuiet = sw.word.toUpperCase() === "QUIET"; return (
            <div key={g.id} className={"rd-sn" + (sel === g.id ? " is-sel" : "")} {...act(() => onSel(g.id))} title={`${plainName(g.name)}: ${sw.tip} Score ${g.score}.`}>
              <span className="rd-sname">{plainName(g.name)}</span><span className={"cm-state " + (isQuiet ? "cm-state--muted" : sw.cls)} style={isQuiet ? { opacity: 0.65, color: "var(--ink-muted)", borderColor: "var(--border)" } : undefined}>{sw.word}</span>
            </div>); })}
        </div>
        <F10DotHeat rows={heat} colLabels={labels} rowH={rh} colW={20} selected={sel} onRow={onSel} rowLines
          title={(r, j, v) => { const g = rows.find((x) => x.id === r.key); return `${g ? plainName(g.name) : r.key}, ${dmon(D[j]!)}: ${v >= 2 ? `group activity ${v.toFixed(1)}` : `normal or quieter (${v.toFixed(1)})`}`; }} />
      </div>
    </ChartCard>
  );
}

/* Lifecycle board: lieflat G21 Rank Strip. One row per group, one cell per session (every 5th of the last 25), shade = the group's rank on that day (1 = most unusual activity),
   rank printed in the cell, arrival flag ▲ / ▼ at the end. The rows are grouped by where the group is in its move now (the five states). */
/* Lifecycle board, NEW view (RD3): one rank heat strip per state section, last 20 sessions. Shade = rank quintile, ink = top 10%, no digits in the cells.
   Each row ends in the rank now and the places climbed (▲) or fallen (▼) across the strip. */
function LifecycleHeat({ byState, hist, dates, sel, onSel }: { byState: Record<string, RGroup[]>; hist: Record<string, { rank?: (number | null)[] }>; dates: string[]; sel: string | null; onSel: (id: string) => void }) {
  const N = 20, off = Math.max(0, dates.length - N), D = dates.slice(off);
  const bus = useHoverGroup(), publish = useHoverPublisher();
  const rankN = STATE_ORDER.reduce((a, s) => a + (byState[s]?.length ?? 0), 0);
  const title = `${(byState.EMERGING?.length ?? 0) + (byState.ACTIVE?.length ?? 0)} groups are starting to move or moving together, ${byState.EXIT_WATCH?.length ?? 0} are losing steam`;
  const firstShown = STATE_ORDER.find((x) => (byState[x]?.length ?? 0) > 0);
  return (
    <ChartCard id="RD3" title={title} sub="one cell per session, last 20 · darker = more unusual that day">
      {STATE_ORDER.map((s) => {
        const L = (byState[s] ?? []).slice(0, 4), sw = stateWord(s);
        if (!L.length) return null;
        /* Quiet groups stay one click away: collapsed by default (UX brief 7). */
        const quiet = s === "DORMANT";
        const heat: HeatRow[] = L.map((g) => {
          const cells = Array.from({ length: N }, (_, k) => hist[g.id]?.rank?.[off + k] ?? null);
          const first = cells.find((c) => c != null) ?? null, last = [...cells].reverse().find((c) => c != null) ?? null;
          const delta = first != null && last != null ? first - last : 0;
          const arrow = delta > 0 ? `▲${delta}` : delta < 0 ? `▼${-delta}` : "";
          return {
            key: g.id, label: plainName(g.name), cells, selected: sel === g.id, highlight: bus.groupId === g.id,
            title: `${plainName(g.name)}: ${sw.word}. Rank by unusual activity: #${last ?? "–"} now.`,
            end: <span>{`#${last ?? "–"} ${arrow}`}</span>, onOpen: () => onSel(g.id), onHover: (on) => publish(on ? g.id : null, on ? g.members : []),
          };
        });
        const strip = (
          <HeatStrip rows={heat} dates={D} mode="rank" rankN={rankN} sortLabel="" ariaLabel={`Rank strip: ${sw.word}`} labelW={170} cellW={14} cellH={16} gap={2}
            showAxis={s === firstShown} showLegend={false} />
        );
        if (quiet) return (
          <details key={s} className="rd-sec rd-quiet">
            <summary className="rd-sec-head"><b>{sw.word}</b><span>{(byState[s] ?? []).length} groups ▸</span></summary>
            {strip}
          </details>
        );
        return (
          <div key={s} className="rd-sec">
            <div className="rd-sec-head"><b>{sw.word}</b><span>{(byState[s] ?? []).length} {(byState[s] ?? []).length === 1 ? "group" : "groups"}</span></div>
            {strip}
          </div>
        );
      })}
      <div className="viz-hs-legend" aria-label="Colour key" title={`Darker = higher rank (1 = most unusual that day). Top 10% in ink. The number at the end is the rank now; ▲ and ▼ are places climbed or lost across the 20 sessions. Source: rank heat strip, cluster radar, ${dates[dates.length - 1] ?? ""}.`}><span><i style={{ background: "var(--text)" }} />top 10% that day</span><span><i style={{ background: "color-mix(in srgb, var(--text) 72%, var(--card))" }} />upper</span><span><i style={{ background: "color-mix(in srgb, var(--text) 20%, var(--card))" }} />lower</span></div>
    </ChartCard>
  );
}

/* Lifecycle board (UX brief 7): the NEW rank heat strip is the only view on the face; the G21 rank strip is LAB > Retired. */
function LifecycleStrip(props: { byState: Record<string, RGroup[]>; hist: Record<string, { rank?: (number | null)[] }>; dates: string[]; sel: string | null; onSel: (id: string) => void }) {
  return <LifecycleHeat {...props} />;
}

export function LifecycleClassic({ byState, hist, dates, sel, onSel }: { byState: Record<string, RGroup[]>; hist: Record<string, { rank?: (number | null)[] }>; dates: string[]; sel: string | null; onSel: (id: string) => void }) {
  const n = dates.length, at = [n - 26, n - 21, n - 16, n - 11, n - 6, n - 1].filter((i) => i >= 0);
  const items: RankItem[] = [];
  for (const s of STATE_ORDER) {
    const L = byState[s] ?? [], sw = stateWord(s); items.push({ key: "h" + s, header: sw.word, count: L.length, title: sw.tip });
    L.slice(0, 4).forEach((g) => items.push({ key: g.id, label: plainName(g.name), ranks: at.map((i) => hist[g.id]?.rank?.[i] ?? null), selected: sel === g.id, title: `${plainName(g.name)}: ${sw.word}. Rank by unusual activity on ${at.map((i) => `${dmon(dates[i]!)} #${hist[g.id]?.rank?.[i] ?? "–"}`).join(", ")}` }));
  }
  const up = (byState.EMERGING?.length ?? 0) + (byState.ACTIVE?.length ?? 0), down = byState.EXIT_WATCH?.length ?? 0;
  const title = `${up} ${up === 1 ? "group is" : "groups are"} starting to move or moving together, ${down} ${down === 1 ? "is" : "are"} losing steam`;
  return (
    <ChartCard id="G21" title={title} sub="one cell per session (every 5th of the last 25) · stronger shade = higher rank (1 = most unusual) · ▲▼ = places climbed or fell · sections = state now" src={`Rank strip · cluster radar · ${dates[n - 1] ?? ""}`}>
      <G21RankStrip items={items} colLabels={at.map((i) => `${Number(dates[i]!.slice(8, 10))}/${Number(dates[i]!.slice(5, 7))}`)} cuts={[3, 10, 25, 60]} onRow={onSel} labelW={170} cw={36} ch={18} gap={3} />
    </ChartCard>
  );
}

/* Treemap: lieflat F13 rules. Area = traded value, lightness = how unusual today is against the group's own normal (one ink ramp, no hue). */
export function Treemap({ groups, tradedBy, sel, onSel }: { groups: RGroup[]; tradedBy: Map<string, number>; sel: string | null; onSel: (id: string) => void }) {
  const items = groups.map((g) => ({ g, v: Math.max(0.5, g.members.reduce((a, s) => a + (tradedBy.get(s) ?? 0), 0) || g.n) })).filter((x) => x.v > 0);
  const hot = [...items].sort((a, b) => b.g.score - a.g.score)[0], big = [...items].sort((a, b) => b.v - a.v)[0];
  const title = hot ? `Most unusual today: ${plainName(hot.g.name)} (${hot.g.score.toFixed(1)}); biggest by money: ${big ? plainName(big.g.name) : "–"}` : "No groups to show";
  return (
    <ChartCard id="F13" title={title} sub="area = traded value · stronger shade = more unusual today against the group's own normal · 40 biggest ranked sub-industries" src="Nested treemap · cluster radar · traded value 20-day">
      <LfChart replay={false}>
        {(w) => {
          const H = 190, T = squarify(items, { x: 0, y: 0, w, h: H });
          return (
            <F13NestedTreemap width={w} height={H} blocks={[]} tiles={T.map((t) => ({ ...t, key: t.g.id }))}
              fill={(t) => `color-mix(in srgb, var(--text) ${Math.round(Math.max(0, Math.min(1, (t.g.score + 1) / 5)) * 85)}%, var(--card))`} dark={(t) => (t.g.score + 1) / 5 > 0.55}
              name={(t) => plainName(t.g.name)} value={(t) => t.g.score.toFixed(1)} aria={(t) => `${plainName(t.g.name)} group activity ${t.g.score}`}
              dim={() => false} onTile={(t) => onSel(t.g.id)} />
          );
        }}
      </LfChart>
    </ChartCard>
  );
}

function Excess({ ex }: { ex?: Record<string, number> }) {
  const K = ["1d", "3d", "5d", "10d", "20d"];
  return (
    <div className="rd-ex" title="Group median return minus the market median, percentage points. Solid bar right of the line = ahead, hatched bar left of the line = behind.">
      {K.map((k) => { const v = ex?.[k]; const w = v == null ? 0 : Math.min(50, Math.abs(v) * 5);
        return <div key={k} className="rd-exr"><span>{k}</span><i><u className={v != null && v < 0 ? "is-neg" : ""} style={{ left: v != null && v < 0 ? `${50 - w}%` : "50%", width: `${w}%` }} /></i><b>{v == null ? "–" : `${v > 0 ? "▲ +" : v < 0 ? "▼ −" : ""}${Math.abs(v).toFixed(1)}`}</b></div>; })}
    </div>
  );
}

/* One hover bus per screen: a group hovered in the seismograph or the lifecycle board lights the same group in the other. */
export function RadarScreen(props: { onNav: (tab: string) => void }) {
  return <RadarScreenInner {...props} />;
}

function RadarScreenInner({ onNav }: { onNav: (tab: string) => void }) {
  const R = useRadar(); const [lens, setLens] = useState<Lens>("sub"); const [sel, setSel] = useState<string | null>(null); const [sym, setSym] = useState<string | null>(null);
  const [slice, setSlice] = useState<Slice | null>(null); const [h, setH] = useState(window.innerHeight);
  useEffect(() => { const f = () => setH(window.innerHeight); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { fetch("/data/today_slice.json").then((r) => r.json()).then(setSlice).catch(() => undefined); }, []);
  useEffect(() => { const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") setSym(null); }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, []);
  /* groups.*.up20 by name (industry and theme lists of today_slice); a radar group with no name match stays hatched */
  const up20Map = useMemo(() => { const m = new Map<string, Up20>(); for (const g of [...(slice?.groups.industry ?? []), ...(slice?.groups.theme ?? [])]) { if (g.up20?.length) m.set(g.name, g.up20); } return m; }, [slice]);
  const tradedBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r.adtvCr ?? 0])), [slice]);
  /* ?eng=<SETUP_ID>: keep the groups that hold at least one stock that fired that teacher setup */
  const ef = useEngFilter();
  const groups = useMemo(() => {
    if (!R) return [] as RGroup[];
    const base = lens === "micro" ? [...R.microClusters].sort((a, b) => b.score - a.score)
      : lens === "illiquid" ? R.lenses.sub.groups.filter((g) => (g.illiquid?.count ?? 0) > 0).sort((a, b) => (b.illiquid?.count ?? 0) - (a.illiquid?.count ?? 0))
      : [...R.lenses[lens].groups].filter((g) => g.rank != null).sort((a, b) => (a.rank ?? 999) - (b.rank ?? 999));
    return ef.syms ? base.filter((g) => g.members.some((s) => ef.syms!.has(s))) : base;
  }, [R, lens, ef.syms]);
  const all = R ? [...R.lenses.sub.groups, ...R.lenses.super.groups, ...R.lenses.emergent.groups, ...R.lenses.industry.groups, ...R.microClusters] : [];
  const cur = all.find((g) => g.id === sel) ?? groups[0] ?? null;
  const seisRows = groups.slice(0, 15), showSeis = lens !== "micro" && lens !== "illiquid";
  const byState = useMemo(() => Object.fromEntries(STATE_ORDER.map((s) => [s, groups.filter((g) => (g.state ?? "DORMANT") === s)])) as Record<string, RGroup[]>, [groups]);
  const tmGroups = useMemo(() => (R?.lenses.sub.groups ?? []).filter((g) => !g.smallN && g.rank != null).slice(0, 40), [R]);
  const rootStyle = { height: h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;
  const a = cur?.metrics.accBreadth, dd = cur?.metrics.distBreadth;
  const honesty = <HonestyLine screen="radar" unproven={nothingProven(["cluster_radar_states"])} what="which groups move together" doText="watch the group before its names" />;
  const stockEl = <StockPanel sym={sym} slice={slice} onClose={() => setSym(null)} />;
  /* clean look (12 Nov 2026): the same lens groups, states, rows and documents drawn natively in the DESK's language (RadarClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="radar-clean" data-look="clean">
      <div className="sm-root"><Masthead current="radar" onNav={onNav} /></div>
      {honesty}
      <RadarClean R={R} lens={lens} setLens={(k) => { setLens(k); setSel(null); }} lenses={LENSES} groups={groups} cur={cur} onSel={setSel} onSym={setSym}
        byState={byState} seisRows={seisRows} showSeis={showSeis} tmGroups={tmGroups} tradedBy={tradedBy} up20Map={up20Map}
        eng={{ eng: ef.eng, pill: ef.pill, clear: () => ef.setEng(null) }} />
      {stockEl}
    </div>);
  return (
    <div className="sm-root cm-root rd-root" style={rootStyle}>
      <Masthead current="radar" onNav={onNav} />
      <HonestyLine screen="radar" unproven={nothingProven(["cluster_radar_states"])} what="which groups move together" doText="watch the group before its names" />
      {ef.eng ? <EngineFilterPill eng={ef.eng} label={ef.pill ?? undefined} onClear={() => ef.setEng(null)} /> : null}
      <div className="rd-bar">
        <div className="sm-seg" role="group" aria-label="Lens">{LENSES.map(([k, l, tip]) => <span key={k} title={k === "sub" ? radarLensTip(R?.lenses.sub.groups.length) : tip} className={k === lens ? "is-selected" : ""} aria-pressed={k === lens} {...act(() => { setLens(k); setSel(null); })}>{l}</span>)}</div>
        <span className="rd-note" title={R ? `Source status: ${formatMaturityWord(R.meta.status).face}. ${radarStatusWord().hover}` : radarStatusWord().hover}>{radarStatusWord().body}</span>
      </div>
      <div className="rd-body">
        <ThemeTells lens={lens} radarSession={R?.meta.session} onSym={setSym} />
        <section className="cm-card rd-card rd-seis-card" aria-label="Seismograph">
          <div className="cm-h"><h2>Seismograph</h2></div>
          {showSeis ? <Seismograph />
            : lens === "micro" ? <div className="rd-rows">{groups.slice(0, 12).map((g) => <div key={g.id} className={"rd-mr" + (cur?.id === g.id ? " is-sel" : "")} {...act(() => setSel(g.id))} title={`${g.name}: ${g.n} stocks. Not ranked: a group this small is not a trend.`}><span className="rd-sname">{plainName(g.name)}</span><span className="cm-na">{g.n} stocks</span><TickInline value={Math.max(0, g.score)} unit={0.25} of={4} end={g.score.toFixed(1)} w={150} title={`${g.name}: group activity ${g.score.toFixed(1)} (one tick = 0.25)`} /></div>)}{!groups.length && <div className="cm-empty">No micro-clusters.</div>}</div>
            : <div className="rd-rows">{groups.slice(0, 12).map((g) => <div key={g.id} className={"rd-mr" + (cur?.id === g.id ? " is-sel" : "")} {...act(() => setSel(g.id))} title={g.illiquid?.warning}><span className="rd-sname">{plainName(g.name)}</span><span className="cm-na">{g.illiquid!.count} movers not scored</span><span className="rd-ill">{(g.illiquid?.top ?? []).slice(0, 3).map((t) => t.s).join(" · ")}</span></div>)}</div>}
        </section>
        <section className="cm-card rd-card rd-life" aria-label="Lifecycle board">
          <div className="cm-h"><h2>Lifecycle board</h2></div>
          <LifecycleStrip byState={byState} hist={R?.history.groups ?? {}} dates={R?.history.dates ?? []} sel={cur?.id ?? null} onSel={setSel} />
        </section>
        <div className="rd-drawers">
        {showSeis && <details className="rd-drawer rd-heat-drawer"><summary>Groups day by day (heat strip) ▸</summary><SeismographHeat rows={seisRows} dates={R?.history.dates ?? []} hist={R?.history.groups ?? {}} sel={cur?.id ?? null} onSel={setSel} up20={up20Map} /></details>}
        <details className="rd-drawer rd-rrg-drawer"><summary>Rotation: moving in or out (RRG) ▸</summary>
          <RadarRRG rrg={R?.rrg ?? R?.meta?.rrg} sessions={R?.history?.dates?.length ?? null} />
        </details>
        <details className="rd-drawer rd-tmc-drawer"><summary>Most unusual today (treemap) ▸</summary>
          <section className="cm-card rd-card rd-tmc" aria-label="Treemap">
            <div className="cm-h"><h2>Treemap</h2></div>
            <Treemap groups={tmGroups} tradedBy={tradedBy} sel={cur?.id ?? null} onSel={setSel} />
          </section>
        </details>
        <details className="rd-drawer rd-detail-drawer"><summary>Group detail{cur ? `: ${plainName(cur.name)}` : ""} ▸</summary>
        <section className="cm-card rd-card rd-detail" aria-label="Group detail">
          <div className="cm-h"><h2>{cur ? plainName(cur.name) : "Group"}</h2>{cur && <span className={"cm-state " + stateWord(cur.state).cls}>{stateWord(cur.state).word}</span>}</div>
          {cur ? (
            <>
              <div className="rd-kv" title="Big buyers adding: delivery value z at or above 1 on an up day with late strength at or above 0"><span>Big buyers adding</span>{a ? <TickInline value={a.k} unit={1} of={a.n} hero end={`${a.k}/${a.n}`} w={200} title={`Big buyers adding in ${a.k} of ${a.n} stocks (one tick = one stock)`} /> : <span className="cm-na">–</span>}</div>
              <div className="rd-kv" title="Big sellers: unusual volume with weak closes"><span>Big sellers</span>{dd ? <TickInline value={dd.k} unit={1} of={dd.n} end={`${dd.k}/${dd.n}`} w={200} title={`Big sellers in ${dd.k} of ${dd.n} stocks (one tick = one stock)`} /> : <span className="cm-na">–</span>}</div>
              <Excess ex={cur.metrics.excess} />
              <div className="rd-ld">{(cur.leaders ?? []).slice(0, 4).map((l) => <button type="button" key={l.s} className="cm-lk" title={l.hint} {...act(() => setSym(l.s))}>{l.s}{l.chasing ? " · extended" : ""}</button>)}{!(cur.leaders ?? []).length && <span className="cm-na">no leaders listed</span>}</div>
            </>
          ) : <div className="cm-empty">{R ? "No groups in this lens." : "Loading…"}</div>}
        </section>
        </details>
        <span className="rd-older">Older views (retired): LAB › Retired RADAR views</span>
        </div>
      </div>
      <StockPanel sym={sym} slice={slice} onClose={() => setSym(null)} />
    </div>
  );
}
