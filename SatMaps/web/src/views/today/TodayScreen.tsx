import { MarketLine, useMonitor } from "../market/MarketLine";
import { legacyVerdictFace, formatSessionDate, formatBreadthPrint } from "@/lib/finetune";
import { Masthead } from "@/components/nav/MastNav";
import { RegimeClock, useRegimeEngine } from "@/components/regime/RegimeClock";
import { EvidenceBadge } from "@/components/evidence/EvidenceBadge";
import { takeLabIntent } from "@/lib/labIntent";
import { useEffect, useMemo, useRef, useState, type ReactNode, type KeyboardEvent, type CSSProperties } from "react";
import {
  PERIODS, PERIOD_WORDS, computeFlow, glyphsFor, THIN_DOT_CR, REACTOR_USUAL, REACTOR_SURGE, REACTOR_MAX, reactorWord, REACTOR_PLAIN, emergingThemes, stateOf, fmtPct, fmtPp, fmtNum, tone, moveColour, HAZARD_WORDS,
  type Period, type Slice, type Group, type Row, type Candle, type Plan, type Flow, type Move,
} from "@/lib/todaySlice";
import { useEdge, EdgeStockDrawer, EdgeThemeDrawer, VerdictStamp, type EdgeData } from "./edge/EdgeDrawer";
import "./newsprint_screens.scoped.css";
import "./today.css";
import "./today_overhaul.css";
import { useLeaders, ttLabel, ttTip, type Leaders } from "@/lib/leaders";
import { useSetups, FocusCard, WatchNext, ZoneHead, SelectionSummary, type FocusData, type SelectionDecision, type Card } from "../setups/focus";
import { Advisor, SharedAnalysisStock } from "../setups/advisor";
import { edgePlan } from "../setups/focus";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { Tv } from "@/theme/theme";
import { F2Spark } from "@/components/lieflat/F2HairlineLine";
import { F11TickGauge } from "@/components/lieflat/F11TickGauge";
import { TickInline } from "@/components/lieflat/F5TickRows";
import { RegimeRailSwitch } from "@/components/regime/RegimeRailNew";
import { HeatCells, ViewToggle, useHoverPublisher, type ViewMode } from "@/components/viz";
import { up20Cells } from "@/lib/up20";
import { L3BarcodeLollipop, type L3Day } from "@/components/lieflat/L3BarcodeLollipop";
import { usePeDoc } from "@/components/pe/PeEngine";
import { at } from "@/lib/polyEngine";
import { stateSentence, moodWord, edgeVerdictWord } from "@/lib/plain";
import { StateCardCompact } from "@/components/StateCard";
import { isSmallShare, shareWords, windowPhrase, heroSentence, netWords, riverModel, reasonLabel, EXPLAINER_TODAY, shortName, type RiverModel } from "./todayWords";
import { TodayV2Face, type TodayV2Docs } from "./TodayV2Face";
import { TodayClean } from "./TodayClean";
import { TODAY_V2_EXPLAIN, TODAY_V2_STATE_TAG } from "@/lib/plain";
import { missingEnrichment } from "./todayV2Data";
import { loadJson } from "@/lib/fileMeta";

/* Layout and CSS are the 01 TODAY preview (design/previews/newsprint_screens.html, artboard 1600 px wide).
   The page is drawn on that 1600 px artboard and zoomed to the window width, so a 1280 px laptop window
   shows the same design at the same density as the preview PNG. */
const ARTBOARD = 1600;
const MICRO_MIN = 5; // groups under 5 stocks are not a trend: they leave the ranked list and appear in the small-groups line
type Grain = "theme" | "industry";
type SortKey = "strength" | "edge" | "reactor" | "inflow" | "rising" | "breadth" | "turnover" | "name";
type Panel = { kind: "group"; name: string; rank?: number } | { kind: "stock"; sym: string } | null;
export const LEADERS_H = 500;
/* Sort labels say what the list is ranked by, in words (coherence addendum rule 4). */
const SORTS: [SortKey, string][] = [["strength", "Highest return first (weighted by money traded)"], ["edge", "Edge engine first"], ["reactor", "Most stocks surging first (share of stocks)"], ["inflow", "Rising inflow first"], ["rising", "Rising inflow only"], ["breadth", "Most stocks rising"], ["turnover", "Most money traded"], ["name", "A to Z"]];
/* What the v2 face says the list is ranked by (rank basis on the header, coherence rule 4). */
const RANK_WORD: Record<SortKey, string> = { strength: "return weighted by money traded", edge: "edge engine first", reactor: "share in a volume surge", inflow: "rising inflow first", rising: "rising inflow only", breadth: "most stocks rising", turnover: "money traded", name: "name, A to Z" };
const act = (f: () => void) => ({ role: "button", tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const EM_RULE = "Shown when a theme (3+ stocks) is climbing the ranks (3 months → 1 week) and is busier than usual (20%+ of its stocks surging, or 2+ surging and closing strong), with strong closes at least matching weak ones. Busiest first.";
const INFLOW_RULE = "Rising inflow: the group's rank improved from 3 months to 1 month to 1 week, it climbed at least 15% of the list, today's rank is no worse than its 3-month rank, at least half of its stocks rose over 5 sessions (1 week), and it has 3 or more stocks.";
const CLIMB_BASIS = "Ranked by the top 3 stocks' return (top 3 / 20%), not by the money-weighted return on the cards: 3 months → 1 month → 1 week → today.";

function useArtboardZoom() {
  const calc = () => ({ z: 1, h: window.innerHeight });
  const [s, setS] = useState(calc);
  useEffect(() => { const f = () => setS(calc()); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  return s;
}

/* One hover bus per screen: a theme hovered in the top list lights its members in the emerging cards (M2). */
export function TodayScreen(props: { onNav: (tab: string) => void }) {
  return <TodayScreenInner {...props} />;
}

function TodayScreenInner({ onNav }: { onNav: (tab: string) => void }) {
  const MON = useMonitor(); const { regime: RGM } = useRegimeEngine(); /* B2: the breadth number is regime.breadthPct (regime.py), the same one COMMAND prints */
  const ms = usePeDoc<unknown>("market_state.json");
  const [slice, setSlice] = useState<Slice | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [period, setPeriod] = useState<Period>("1D");
  const [grain, setGrain] = useState<Grain>("theme");
  const [sort, setSort] = useState<SortKey>("strength");
  const [showAll, setShowAll] = useState(false);
  const [smallOpen, setSmallOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);
  const [drawer, setDrawer] = useState<"words" | "older" | null>(null);
  const [listView, setListView] = useState<"rows" | "cards">("rows");
  const [q, setQ] = useState("");
  const [panel, setPanel] = useState<Panel>(null);
  const drawerOpener = useRef<HTMLElement | null>(null);
  const [emOpen, setEmOpen] = useState(false);
  const [olderOpen, setOlderOpen] = useState(false);
  const [v2, setV2] = useState<{ ds: TodayV2Docs["ds"]; cal: TodayV2Docs["cal"]; big: Set<string> }>({ ds: null, cal: null, big: new Set() });
  useEffect(() => {
    let live = true;
    Promise.all([loadJson<TodayV2Docs["ds"]>("decision_strip.json"), loadJson<TodayV2Docs["cal"]>("mood_calendar.json"), loadJson<{ rows?: { s: string; presentSet?: boolean }[] }>("presence.json")])
      .then(([ds, cal, pr]) => { if (live) setV2({ ds, cal, big: new Set((pr?.rows ?? []).filter((r) => r.presentSet).map((r) => r.s)) }); });
    return () => { live = false; };
  }, []);
  const [surgeOnly, setSurgeOnly] = useState(false);
  const [edgeOnly, setEdgeOnly] = useState(false);
  const edge = useEdge();
  const lead = useLeaders();
  const FZ = useSetups();
  const { z, h } = useArtboardZoom();

  useEffect(() => {
    fetch("/data/today_slice.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(setSlice).catch((e: unknown) => setErr(String(e)));
  }, []);
  useEffect(() => {
    const k = (e: globalThis.KeyboardEvent) => { if (e.key === "Escape") { setPanel(null); setMoreOpen(false); } };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, []);
  useEffect(() => {
    if (panel && !drawerOpener.current && document.activeElement instanceof HTMLElement) {
      drawerOpener.current = document.activeElement;
    } else if (!panel && drawerOpener.current) {
      if (drawerOpener.current.isConnected) drawerOpener.current.focus();
      drawerOpener.current = null;
    }
  }, [panel]);

  const rowsBy = useMemo(() => new Map((slice?.rows ?? []).map((r) => [r.s, r])), [slice]);
  const groups = slice ? slice.groups[grain] : [];
  const flow = useMemo(() => computeFlow(groups), [groups]);
  const risingCount = useMemo(() => [...flow.values()].filter((f) => f.rising).length, [flow]);
  const themeFlow = useMemo(() => (slice ? computeFlow(slice.groups.theme) : new Map<string, Flow>()), [slice]);
  /* Half-written today_slice.json (9 Nov repair): enrichment fields absent from every group. While tw is missing the list
     is ordered by the median it prints (the money-weighted order cannot be known); with tw present nothing changes. */
  const incomplete = useMemo(() => (slice ? missingEnrichment([...slice.groups.theme, ...slice.groups.industry]) : []), [slice]);
  const noTw = incomplete.includes("tw");

  const ordered = useMemo(() => {
    const needle = q.trim().toLowerCase();
    let list = groups.filter((g) => g.count > 0);
    // '(unmapped)' is a bucket of stocks without an industry, not an industry: hidden from the ranking and sorts, shown only when a search matches it.
    if (!needle) list = list.filter((g) => g.name !== "(unmapped)" && g.count >= MICRO_MIN);
    if (needle) list = list.filter((g) => g.name.toLowerCase().includes(needle) || g.members.some((m) => m.toLowerCase().includes(needle)));
    if (sort === "rising") list = list.filter((g) => flow.get(g.name)?.rising);
    if (surgeOnly) list = list.filter((g) => (g.surgeN ?? 0) > 0);
    // Edge: theme verdict (themes only) and the number of member stocks with an EDGE verdict (build_edge.py).
    const tv = (g: Group) => (grain === "theme" ? edge?.themes[g.name] : edge?.industries[g.name])?.verdict[0];
    const mEdge = (g: Group) => g.members.filter((s) => edge?.stocks[s]?.verdict[0] === "EDGE").length;
    if (edgeOnly) list = list.filter((g) => tv(g) === "EDGE" || tv(g) === "NARROW" || mEdge(g) > 0);
    const eKey = (g: Group) => (tv(g) === "EDGE" ? 0 : tv(g) === "NARROW" ? 1 : mEdge(g) > 0 ? 2 : 3);
    const med = (g: Group) => (noTw ? g.win[period]?.median : g.win[period]?.tw) ?? -Infinity;
    const br = (g: Group) => { const w = g.win[period]; return w && w.n ? w.up / w.n : -1; };
    const inflow = (a: Group, b: Group) => Number(!!flow.get(b.name)?.rising) - Number(!!flow.get(a.name)?.rising) || (flow.get(b.name)?.climb ?? -999) - (flow.get(a.name)?.climb ?? -999);
    const cmp: Record<SortKey, (a: Group, b: Group) => number> = {
      strength: (a, b) => med(b) - med(a), inflow, rising: inflow,
      edge: (a, b) => eKey(a) - eKey(b) || mEdge(b) - mEdge(a) || med(b) - med(a),
      reactor: (a, b) => (b.surgeShare ?? -1) - (a.surgeShare ?? -1) || (b.reactorTop?.[1] ?? 0) - (a.reactorTop?.[1] ?? 0),
      breadth: (a, b) => br(b) - br(a) || med(b) - med(a),
      turnover: (a, b) => (b.turnoverCr ?? -1) - (a.turnoverCr ?? -1),
      name: (a, b) => a.name.localeCompare(b.name),
    };
    // Groups with 1-2 stocks go last (except A to Z): one stock is not a group trend.
    const small = (g: Group) => (sort !== "name" && g.count < 3 ? 1 : 0);
    return [...list].sort((a, b) => small(a) - small(b) || cmp[sort](a, b));
  }, [groups, q, sort, period, flow, surgeOnly, edgeOnly, edge, grain, noTw]);
  const emerging = useMemo(() => (slice ? emergingThemes(slice.groups.theme, themeFlow) : []), [slice, themeFlow]);
  const turnRank = useMemo(() => { const L = groups.map((g) => g.turnoverCr).filter((x): x is number => x !== null).sort((a, b) => b - a); return { L, n: L.length }; }, [groups]);
  const expanded = showAll || !!q;
  const top = ordered.slice(0, 6);
  const micro = useMemo(() => groups.filter((g) => g.count > 0 && g.count < MICRO_MIN && g.name !== "(unmapped)").sort((a, b) => b.count - a.count || (b.win[period]?.tw ?? -Infinity) - (a.win[period]?.tw ?? -Infinity)), [groups, period]);
  const pairs: Group[][] = []; if (expanded && listView === "cards") for (let i = 0; i < ordered.length; i += 2) pairs.push(ordered.slice(i, i + 2));
  const openGroup = (n: string, rank?: number) => setPanel({ kind: "group", name: n, rank });
  const groupWord = grain === "theme" ? "themes" : "industries";

  /* Hero leader: the highest money-weighted return in the window among groups with the minimum count (the same rule as the list). */
  const leader = useMemo(() => {
    const L = groups.filter((g) => g.name !== "(unmapped)" && g.count >= MICRO_MIN && g.win[period]?.tw != null)
      .sort((a, b) => (b.win[period]!.tw as number) - (a.win[period]!.tw as number))[0];
    if (!L) return null;
    const w = L.win[period]!;
    return { name: L.name, tw: w.tw ?? null, up: w.up, n: w.n };
  }, [groups, period]);
  /* Theme river: the six rows shown in the top list, their money-weighted daily moves over 20 sessions (right = today). */
  /* Stacked by today's move, largest rise nearest the line: the eye reads risers above and fallers below without the labels. */
  const river: RiverModel = useMemo(() => {
    const rows = top.map((g) => ({ name: g.name, seq: (g.seq20tw ?? g.seq20 ?? []).map(([, v]) => v) }));
    const lastOf = (r: { seq: (number | null)[] }) => { const x = r.seq[r.seq.length - 1]; return typeof x === "number" ? x : 0; };
    return riverModel([...rows].sort((a, b) => lastOf(b) - lastOf(a)));
  }, [top]);

  const rootStyle = { height: h, maxWidth: ARTBOARD, width: "100%", margin: "0 auto" } as CSSProperties; // fixed to the window: main and rail scroll inside, the page does not (W7-A)
  if (err) return <div className="sm-root" style={rootStyle}><div className="sm-empty">Today data did not load ({err}). Run node web/tools/export_today_slice.cjs.</div></div>;
  if (!slice) return <div className="sm-root" style={rootStyle}><div className="sm-empty" aria-busy="true">Loading today…</div></div>;

  const S = slice.statRow;
  const advPct = S.advances + S.declines ? (100 * S.advances) / (S.advances + S.declines) : null;
  const rosePrint = formatBreadthPrint(advPct, "roseToday");
  const above50 = formatBreadthPrint(RGM?.breadthPct, "above50"); /* v1 TD.stat.above50, restored 9 Nov (face mark + mood-line hover) */
  const msDoc = ms.ready ? ms.doc : null;
  const mState = (at(msDoc, "router", "state", "value") ?? at(msDoc, "state")) as string | null | undefined;
  const stateSay = msDoc ? stateSentence(msDoc) : "Market state not read yet.";
  const stateHover = `Older verdict: ${MON?.verdict.verdict ?? "not read"}. W3 index ${fmtPct(RGM?.idx3Pct, 2)} vs cut ${fmtPct(RGM?.flushCutPct, 2)}.`;
  const hero = heroSentence(emerging.length, leader, period);
  const sel = `${grain}`;

  /* v1 hero pieces kept for the record (the river is consolidated into the v2 small multiples; the compact StateCard into the two-tier band). */
  void hero; void river; void StateCardCompact; void ThemeRiver; void EXPLAINER_TODAY; void mState;
  const firstRot = ((at(msDoc, "first_rotation_5d", "value") ?? at(msDoc, "groups", "first_rotation_5d", "value")) as string[] | null | undefined) ?? [];
  const controls = (
      <div className="td-controls">
        <div className="sm-seg sm-window" role="group" aria-label="Period" title="1D = today; 5D = last 5 sessions; 1M = last month">
          {PERIODS.map((p) => <span key={p} data-value={p} className={p === period ? "is-selected" : ""} aria-pressed={p === period} {...act(() => setPeriod(p))}>{p}</span>)}
        </div>
        <div className="sm-seg td-grain" role="group" aria-label="Group by">
          {(["theme", "industry"] as Grain[]).map((g) => <span key={g} className={g === sel ? "is-selected" : ""} aria-pressed={g === sel} {...act(() => { setGrain(g); setShowAll(false); })}>{g === "theme" ? "Themes" : "Industries"}</span>)}
        </div>
        <input className="sm-input" placeholder="filter theme / ticker" aria-label="Filter groups or stocks" style={{ width: 220 }} value={q} onChange={(e) => setQ(e.target.value)} />
        <MoreFilters open={moreOpen} onToggle={() => setMoreOpen(!moreOpen)} sort={sort} setSort={(k) => { setSort(k); setShowAll(false); }} risingCount={risingCount}
          surgeOnly={surgeOnly} setSurgeOnly={(v) => { setSurgeOnly(v); setShowAll(false); }} edgeOnly={edgeOnly} setEdgeOnly={(v) => { setEdgeOnly(v); setShowAll(false); }} edgeReady={!!edge} />
        <span className="sm-toolbar-title" data-el="TD2-SCOPE" style={{ marginLeft: "auto" }} title={`${formatSessionDate(slice.session).hover} · The three blocks below pool every market mood: no per-mood theme data in the payload yet.`}>window: {PERIOD_WORDS[period]} · lists: {TODAY_V2_STATE_TAG}</span>
      </div>
  );

  const v2Docs: TodayV2Docs = { ds: v2.ds, cal: v2.cal, phase: (at(msDoc, "phase", "value") as string | null | undefined) ?? v2.ds?.state?.phase ?? null, bigBuyers: v2.big };
  const rankWord = noTw && sort === "strength" ? "median return (money-weighted not written yet)" : RANK_WORD[sort];
  const stateHoverAll = `${stateSay} ${netWords(S.netBreadth)}. ${rosePrint.hover} ${above50.hover} ${stateHover}`;
  const drawersEl = (
    <div className="td2-more" data-el="TD2-MORE">
      <span>Read more:</span>
      <details open={expanded} onToggle={(e) => { const o = (e.currentTarget as HTMLDetailsElement).open; if (o !== showAll && !q) setShowAll(o); }}>
        <summary>All {ordered.length} {groupWord}</summary>
        {expanded && AllList()}
      </details>
      <details onToggle={(e) => setEmOpen((e.currentTarget as HTMLDetailsElement).open)}>
        <summary>Climbing themes in detail</summary>
        {emOpen && <EmergingNew list={emerging} flow={themeFlow} incomplete={incomplete.includes("surgeShare") || incomplete.includes("lead")} onOpen={(n) => { setGrain("theme"); setPanel({ kind: "group", name: n }); }} />}
      </details>
      <details onToggle={(e) => setSmallOpen((e.currentTarget as HTMLDetailsElement).open)}>
        <summary title={`Groups under ${MICRO_MIN} stocks are not ranked`}>Small groups ({micro.length})</summary>
        {smallOpen && <div className="td-micro">{micro.map((g) => <button type="button" key={g.name} className="td-mchip" title={`${g.name}: ${g.count} stock${g.count === 1 ? "" : "s"}, not ranked`} onClick={() => openGroup(g.name)}>{g.name} <i>{g.count}</i></button>)}{!micro.length && "None today."}</div>}
      </details>
      <details onToggle={(e) => setDrawer((e.currentTarget as HTMLDetailsElement).open ? "words" : null)}>
        <summary>What the words mean</summary>
        {drawer === "words" && <Glossary />}
      </details>
      <details onToggle={(e) => setOlderOpen((e.currentTarget as HTMLDetailsElement).open)}>
        <summary>Older views (retired)</summary>
        {olderOpen && <OlderViews session={slice.session} FZSession={FZ?.session ?? null} verdictFace={MON ? legacyVerdictFace(MON.verdict.verdict) : null} verdictSince={MON?.verdict.since ?? null} onNav={onNav} />}
      </details>
    </div>
  );
  const panelEl = panel && (
        <div className="np-scrim" onClick={() => setPanel(null)}>
          <div className="sm-drawer ed-drawer" style={{ width: edge ? "94%" : panel.kind === "group" ? 600 : 560 }} role="dialog" aria-modal="true" aria-label={panel.kind === "group" ? panel.name : panel.sym} onClick={(e) => e.stopPropagation()}>
            {panel.kind === "group" ? (() => {
              const inGrain = slice.groups[grain].find((x) => x.name === panel.name);
              const g = (inGrain ?? slice.groups.theme.find((x) => x.name === panel.name))!;
              const kind = inGrain && grain === "industry" ? "industry" : "theme";
              const legacy = <GroupPanel g={g} flow={flow.get(panel.name) ?? themeFlow.get(panel.name)} rowsBy={rowsBy} period={period} total={groups.length} rank={ordered.findIndex((x) => x.name === panel.name) + 1}
                session={slice.session} onStock={(s) => setPanel({ kind: "stock", sym: s })} onClose={() => setPanel(null)} />;
              if (!edge || !g) return legacy;
              return <EdgeThemeDrawer parents={{ ind: g.ind ?? undefined, sector: g.sector ?? undefined }} kind={kind} name={panel.name} rowRank={panel.rank} rowWin={{ ret: g.win[period]?.tw ?? g.win[period]?.median ?? null, up: g.win[period]?.up ?? 0, n: g.win[period]?.n ?? 0, word: PERIOD_WORDS[period] }} t={kind === "industry" ? edge.industries[panel.name] : edge.themes[panel.name]} edge={edge} rowsBy={rowsBy} members={g.members} meta={`${g.sector}${kind === "theme" ? ` › ${g.ind}` : ""} · ${kind} · ${g.count} stocks · ₹${g.turnoverCr ?? "—"} Cr/day`}
                onStock={(s) => setPanel({ kind: "stock", sym: s })} onClose={() => setPanel(null)} legacy={legacy} />;
            })() : (() => {
              const legacy = <StockPanel noChart={!!edge} session={slice.session} selection={FZ?.stocks[panel.sym]?.selection} r={rowsBy.get(panel.sym)} sym={panel.sym} onClose={() => setPanel(null)} onGroup={(n) => { setGrain("theme"); setPanel({ kind: "group", name: n }); }} />;
              if (!edge) return legacy;
              return <EdgeStockDrawer sym={panel.sym} plan={edgePlan(FZ, panel.sym)} r={rowsBy.get(panel.sym)} e={edge.stocks[panel.sym]} edge={edge} rowsBy={rowsBy} onClose={() => setPanel(null)} onGroup={(n) => { setGrain("theme"); setPanel({ kind: "group", name: n }); }} legacy={legacy} />;
            })()}
          </div>
        </div>
      );
  /* clean look (12 Nov 2026): the same lists and documents drawn natively in the DESK's language (TodayClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="today-clean" data-look="clean">
      <div className="sm-root"><Masthead current="today" onNav={onNav} /></div>
      <HonestyLine screen="today" what="which themes moved today" doText="see whether the move was broad or narrow" />
      <TodayClean docs={v2Docs} session={slice.session} list={ordered} groups={groups} grainWord={groupWord} rankWord={rankWord}
        incomplete={incomplete} emergingCount={emerging.length} above50={RGM?.breadthPct ?? null} above50Hover={above50.hover} leader={leader?.name ?? null} period={period} rowsBy={rowsBy}
        emerging={emerging} themeFlow={themeFlow} totalThemes={slice.groups.theme.length} advances={S.advances} declines={S.declines} n500={MON?.table[0]?.n500r ?? null} openTrades={S.openRisk}
        stateHover={stateHoverAll} firstRotation={firstRot} onOpen={(n, r) => openGroup(n, r)} onOpenTheme={(n) => { setGrain("theme"); setPanel({ kind: "group", name: n }); }} onStock={(s) => setPanel({ kind: "stock", sym: s })}
        explain={TODAY_V2_EXPLAIN} drawers={drawersEl}
        ctl={{ period, setPeriod, grain, setGrain: (g) => { setGrain(g); setShowAll(false); }, q, setQ, sort, setSort: (k) => { setSort(k as SortKey); setShowAll(false); }, sorts: SORTS, risingCount,
          surgeOnly, setSurgeOnly: (v) => { setSurgeOnly(v); setShowAll(false); }, edgeOnly, setEdgeOnly: (v) => { setEdgeOnly(v); setShowAll(false); }, edgeReady: !!edge,
          scope: `window: ${PERIOD_WORDS[period]} · lists: ${TODAY_V2_STATE_TAG}`, scopeHover: `${formatSessionDate(slice.session).hover} · The three blocks below pool every market mood: no per-mood theme data in the payload yet.` }} />
      {panelEl}
    </div>);

  return (
    <div className="sm-root td-root td2-root" style={rootStyle}>
      <Masthead current="today" onNav={onNav} />
      <HonestyLine screen="today" what="which themes moved today" doText="see whether the move was broad or narrow" />

      {/* v2 face (overhaul v2 grammar pass, brief design/ux_overhaul/briefs/V2_TODAY_2026-11.md). The v1 river, emerging cards,
          top rows, small groups and full list moved into the "Read more" drawers below, code unchanged. */}
      <TodayV2Face docs={v2Docs}
        session={slice.session} list={ordered} groups={groups} grainWord={groupWord} rankWord={rankWord}
        incomplete={incomplete} emergingCount={emerging.length} above50={RGM?.breadthPct ?? null} above50Hover={above50.hover} leader={leader?.name ?? null} period={period} rowsBy={rowsBy}
        emerging={emerging} themeFlow={themeFlow} totalThemes={slice.groups.theme.length} advances={S.advances} declines={S.declines} n500={MON?.table[0]?.n500r ?? null} openTrades={S.openRisk}
        stateHover={stateHoverAll} firstRotation={firstRot}
        onOpen={(n, r) => openGroup(n, r)} onOpenTheme={(n) => { setGrain("theme"); setPanel({ kind: "group", name: n }); }}
        controls={controls} />
      <p className="td2-legend" data-chart-label="1">Cells: one per stock or session · green rose, rust fell (darker = more rose) · white dot = big buyers</p>
      <p className="coherence-explainer td2-explain" data-explains="today">{TODAY_V2_EXPLAIN}</p>

      {drawersEl}

      <div className="sm-footer td2-footer" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.">Analytics, not advice</div>

      {panelEl}
    </div>
  );

  /* The full ranked list (v1 rows / cards, unchanged), shown inside the "All N" drawer. */
  function AllList() { return (
        <section className="td-all" aria-label={`All ${groupWord}`}>
          <div className="sm-flag-bar">All {ordered.length} {groupWord} · ranked by money-weighted return {windowPhrase(period)}, highest first
            <span className="td-view" role="group" aria-label="List view"><button type="button" className={listView === "rows" ? "is-on" : ""} aria-pressed={listView === "rows"} onClick={() => setListView("rows")}>rows</button><button type="button" className={listView === "cards" ? "is-on" : ""} aria-pressed={listView === "cards"} onClick={() => setListView("cards")}>cards</button></span></div>
          {listView === "rows" ? (
            <div className="td-trows td-trows--all">{ordered.map((g, i) => <ThemeRow key={g.name} g={g} rank={i + 1} period={period} flow={flow.get(g.name)} onOpen={() => openGroup(g.name, i + 1)} />)}</div>
          ) : pairs.map((pr, i) => (
            <div className="sm-theme-row" key={pr[0]!.name}>
              {pr.map((g, j) => <GroupCard key={g.name} g={g} kind={grain === "industry" ? "industry" : "theme"} session={slice?.session ?? ""} rank={i * 2 + j + 1} period={period} flow={flow.get(g.name)} rowsBy={rowsBy} turnRank={turnRank} edge={edge} lead={lead} gtt={(grain === "theme" ? lead?.themes : lead?.industries)?.[g.name]?.pct} gv={(grain === "theme" ? edge?.themes[g.name] : edge?.industries[g.name])?.verdict[0]} cards={FZ?.cards} selections={FZ?.stocks}
                onOpen={() => openGroup(g.name)} onStock={(s) => setPanel({ kind: "stock", sym: s })} />)}
              {pr.length === 1 && <div style={{ flex: 1 }} />}
            </div>
          ))}
          {!ordered.length && <div className="sm-empty">{edgeOnly ? "No group has an edge today." : surgeOnly ? "No group has a stock surging today." : "No group matches."}</div>}
        </section>
  ); }
}

/* Theme river (hero visual): positive daily moves stack above the zero line, negative below, one band per theme.
   Labels sit at today's end of each band; a band is drawn in its theme colour, with the move in words beside it. */
function ThemeRiver({ model }: { model: RiverModel }) {
  const W = 1200, H = 150, PAD = 8, LABW = 300;
  const cy = H / 2, span = Math.max(model.maxUp, model.maxDn, 0.01), sc = (H / 2 - 12) / span;
  const X = (i: number) => PAD + (i * (W - LABW - 2 * PAD)) / Math.max(1, model.days - 1);
  const yUp = (v: number) => cy - v * sc;
  const yDn = (v: number) => cy + v * sc;
  const ribbon = (top: number[], base: number[], y: (v: number) => number) => {
    const fwd = top.map((v, i) => `${X(i).toFixed(1)},${y(v).toFixed(1)}`);
    const back = base.map((v, i) => ({ v, i })).reverse().map(({ v, i }) => `${X(i).toFixed(1)},${y(v).toFixed(1)}`);
    return `M${[...fwd, ...back].join("L")}Z`;
  };
  const last = model.days - 1;
  const labels = model.bands.map((b) => {
    const mid = b.last > 0 ? yUp((b.up[last]! + b.upBase[last]!) / 2) : b.last < 0 ? yDn((b.dn[last]! + b.dnBase[last]!) / 2) : cy;
    return { b, y: mid };
  }).sort((a, b) => a.y - b.y);
  for (let i = 1; i < labels.length; i++) if (labels[i]!.y < labels[i - 1]!.y + 14) labels[i]!.y = labels[i - 1]!.y + 14;
  return (
    <svg className="td-river-svg" viewBox={`0 0 ${W} ${H}`} width="100%" height={H} role="img" aria-label="Theme river: each band is one top theme's money-weighted daily move, above the line a rise, below a fall">
      <line x1={PAD} x2={W - LABW} y1={cy} y2={cy} stroke="var(--ink-muted)" strokeWidth="1" />
      <text x={PAD} y={12} fontSize="12" fill="var(--ink-muted)">rose</text>
      <text x={PAD} y={H - 4} fontSize="12" fill="var(--ink-muted)">fell</text>
      {model.bands.map((b) => <path key={b.name} d={ribbon(b.up, b.upBase, yUp)} fill={b.colour} fillOpacity="0.85" stroke="var(--paper)" strokeWidth="0.6"><title>{`${b.name}: ${fmtPct(b.last, 2)} weighted by money traded, today`}</title></path>)}
      {model.bands.map((b) => <path key={"d" + b.name} d={ribbon(b.dn, b.dnBase, yDn)} fill={b.colour} fillOpacity="0.85" stroke="var(--paper)" strokeWidth="0.6"><title>{`${b.name}: ${fmtPct(b.last, 2)} weighted by money traded, today`}</title></path>)}
      <line x1={X(last)} x2={X(last)} y1={4} y2={H - 4} stroke="var(--text)" strokeWidth="1" strokeDasharray="3 3" />
      <text x={X(last) + 4} y={12} fontSize="12" fill="var(--text)" fontWeight={700}>today</text>
      {labels.map(({ b, y }) => <text key={"l" + b.name} x={W - LABW + 10} y={y + 4} fontSize="12" fill="var(--text)" fontWeight={700}><tspan fill={b.colour}>■ </tspan>{`${shortName(b.name)} ${b.last > 0 ? "+" : ""}${b.last.toFixed(1)}`}</text>)}
    </svg>
  );
}

/* Toolbar: sort, the two checkboxes and the chip-mark legend live in one popover (same controls, same behaviour). */
function MoreFilters({ open, onToggle, sort, setSort, risingCount, surgeOnly, setSurgeOnly, edgeOnly, setEdgeOnly, edgeReady }: {
  open: boolean; onToggle: () => void; sort: SortKey; setSort: (k: SortKey) => void; risingCount: number; surgeOnly: boolean; setSurgeOnly: (v: boolean) => void; edgeOnly: boolean; setEdgeOnly: (v: boolean) => void; edgeReady: boolean;
}) {
  return (
    <span className="td-more">
      <button type="button" className="sm-btn sm-btn--secondary td-more-btn" aria-expanded={open} onClick={onToggle}>More filters {open ? "▴" : "▾"}</button>
      {open && (
        <div className="td-more-pop" role="dialog" aria-label="More filters">
          <label className="td-more-row">Order by <select className="sm-select" aria-label="Sort order" value={sort} onChange={(e) => setSort(e.target.value as SortKey)}>
            {SORTS.map(([k, l]) => <option key={k} value={k}>{l}{k === "rising" ? ` (${risingCount})` : ""}</option>)}</select></label>
          <label className="sm-surge-toggle" title="Show only groups with at least one stock surging today (unusual activity 5.0 or more)"><input type="checkbox" checked={surgeOnly} onChange={(e) => setSurgeOnly(e.target.checked)} /> Surging only (activity 5.0+)</label>
          <label className="sm-surge-toggle" title="Legacy Edge-engine context filter: groups with EDGE/NARROW theme verdicts or a member stock marked EDGE. It does not mean the member passed shared stock selection; check the stock drawer."><input type="checkbox" checked={edgeOnly} disabled={!edgeReady} onChange={(e) => setEdgeOnly(e.target.checked)} /> Edge engine only</label>
          <div className="td-more-legend" aria-label="What the chip marks mean">
            <span><span className="sm-g sm-g--ep">EP</span> big news-driven jump (EP·E: results within 10 sessions)</span>
            <span><span className="sm-g sm-g--ipo">IPO</span> listed within 60 sessions</span>
            <span><span className="sm-g sm-g--e">E</span> results within 10 sessions</span>
            <span><span className="sm-g sm-g--setup">■</span> another setup is present</span>
            <span><span className="sm-g sm-g--dot" /> trades under ₹50 lakh a day</span>
          </div>
        </div>
      )}
    </span>
  );
}

/* Share of stocks up: a bar and the words. Under 5 stocks the bar is hatched and the words say so (coherence rule 3). */
function ShareBits({ k, n, period, w = 118, words = false }: { k: number; n: number; period: Period; w?: number; words?: boolean }) {
  const small = isSmallShare(n); const pct = n > 0 ? Math.max(0, Math.min(100, (100 * k) / n)) : 0;
  const text = small ? (n > 0 ? `${k} of ${n} · n too small` : "no stocks") : words ? shareWords(k, n, period) : `${k} of ${n} up ${windowPhrase(period)}`;
  return (
    <span className="td-share" style={{ width: w }} title={shareWords(k, n, period)}>
      <i className="td-share-track">{small ? <u className="tex-hatch" style={{ width: "100%" }} /> : <u style={{ width: `${pct}%` }} />}</i>
      <b>{text}</b>
    </span>
  );
}

/* Reactor dial: design/previews/styleguide/22_card_meta_minibars.html (blue half-arc, ink needle, display scale 0-6, overflow marked).
   Ticks at 3.15 (usual day) and 5.0 (surge); the surge segment is ink. */
function ReactorDial({ v, w = 96 }: { v: number | null | undefined; w?: number }) {
  if (v === null || v === undefined) return <svg width={w} height={w / 2 + 4} viewBox={`0 0 ${w} ${w / 2 + 4}`} aria-label="Unusual activity not measured"><path d={`M5,${w / 2} A${w / 2 - 5},${w / 2 - 5} 0 0 1 ${w - 5},${w / 2}`} stroke="var(--ink-muted)" strokeDasharray="3 3" strokeWidth="3" fill="none" /></svg>;
  /* lieflat F11 Tick Gauge (30 ticks, one tick = 0.2 of the 0 to 6 scale); dots at 3.15 (a usual day) and 5.0 (a surge); the tip bead is blue once it is a surge */
  return <span title={`Unusual activity ${v.toFixed(1)} on a 0 to 6 scale; usual day = 3.15, surge from 5.0`}><F11TickGauge value={v} max={REACTOR_MAX} ticks={30} r={Math.round(w * 0.36)} marks={[{ v: REACTOR_USUAL }, { v: REACTOR_SURGE }]} compact hero={v >= REACTOR_SURGE} label={`Unusual activity ${v.toFixed(1)} on a 0 to 6 scale`} /></span>;
}

/* 30 sessions of one level: lieflat F2 Hairline Line (mini). A level series is a line, not bars. (Dead code: kept, not rendered on TODAY.) */
function Spark({ vals }: { vals: (number | null)[] }) { return <span style={{ marginLeft: 6 }}><F2Spark values={vals} w={78} h={22} hero={false} title="Last 30 sessions" /></span>; }

/* 20 signed session moves: lieflat L3 Barcode Lollipop, diverging. Position above / below the centre line carries the sign (no red / green needed); the latest session is the blue dot. */
function MoveBarcode({ seq, h = 20 }: { seq: [string, number | null][]; h?: number }) {
  const days: L3Day[] = seq.map(([d, v], i) => ({ d, v: v == null ? null : Math.max(-4, Math.min(4, v)), cls: i === seq.length - 1 ? 0 : v != null && v < 0 ? 2 : 1, title: `${d}: ${v == null ? "no data" : `${v > 0 ? "▲ +" : v < 0 ? "▼ −" : ""}${Math.abs(v).toFixed(1)}%`}` }));
  return <L3BarcodeLollipop days={days} base={0} domain={[-4, 4]} h={h} marginL={2} marginR={2} compact ariaLabel="Last 20 sessions, above the line up, below the line down" />;
}

/* Older rule labels (1-month build). The stamp words are kept; the hover says the rule is older and not computed here (coherence C-31). */
function StateStamp({ state }: { state: string | null }) {
  const s = stateOf(state);
  const isSteady = s.word.toUpperCase() === "STEADY";
  const isFading = s.word.toUpperCase() === "FADING";
  const cls = isSteady ? "sm-mood--steady" : s.tone === "up" ? "sm-mood--strong" : (s.tone === "down" && !isFading) ? "sm-mood--fading" : "sm-mood--mixed";
  return <span className={"sm-mood " + cls} title={`Older rule (1-month build, not computed on this screen): ${s.plain}`} style={isSteady ? { opacity: 0.7, color: "var(--ink-muted)", borderColor: "var(--border)" } : isFading ? { color: "var(--text)", borderColor: "var(--border)" } : undefined}>{s.word}</span>;
}

function GroupCard({ g, kind, session, rank, period, flow, rowsBy, turnRank, edge, lead, gtt, gv, cards, selections, onOpen, onStock }: {
  g: Group; kind: "theme" | "industry"; session: string; rank: number; period: Period; flow: Flow | undefined; rowsBy: Map<string, Row>; turnRank: { L: number[]; n: number }; edge: EdgeData | null; lead: Leaders | null; gtt: number | null | undefined; gv: string | undefined; cards?: Record<string, import("../setups/focus").Card>; selections?: FocusData["stocks"]; onOpen: () => void; onStock: (s: string) => void;
}) {
  const w = g.win[period];
  const mem = g.members.map((s) => rowsBy.get(s)).filter((r): r is Row => !!r).sort((a, b) => (b.ret[period] ?? -999) - (a.ret[period] ?? -999));
  const chips = mem.slice(0, 8);
  const seq = g.seq20tw ?? g.seq20 ?? [];
  return (
    <div className={"sm-card" + (rank === 1 || flow?.rising ? " sm-leading" : "") + (flow?.rising ? " is-rising" : "")}>
      <div className="sm-card-flag" aria-label={`Open ${g.name}`} {...act(onOpen)}>
        <span className={"sm-rank" + (rank === 1 ? " sm-rank--gold" : "")}>#{rank}</span>
        <span className="sm-theme-name" title={g.name}>{g.name}</span>
        <StateStamp state={g.state} />
        <VerdictStamp v={gv} small />
      </div>
      <div className="sm-card-hero" onClick={onOpen}>
        <div className="sm-hero-left">
          <div className={"sm-hero-num " + tone(w?.tw)} title={`Return weighted by money traded over ${windowPhrase(period)}. Each stock counts by its traded value, capped at 25%. Leaders (top 3 / 20%): ${fmtPct(w?.lead, 1)}. Spread top vs bottom quarter: ${w?.spread != null ? w.spread.toFixed(1) + " pts" : "–"}.`}>{fmtPct(w?.tw)}</div>
          <div className="rx-cap">weighted by money traded, {PERIOD_WORDS[period]} &middot; {w?.upPct ?? "–"}% up &middot; {g.count} stocks{gtt != null && <> &middot; <span title="Share of members (with 250+ sessions of history) passing all 8 trend checks">{gtt}% pass all 8 trend checks</span></>}</div>
          {flow?.rising && <span className="sm-stamp sm-stamp--ink" title={INFLOW_RULE}>▲ MONEY FLOWING IN</span>}
          {flow && flow.climb !== null && flow.climb !== 0 && <div className={"rx-climb " + tone(flow.climb)} title={CLIMB_BASIS}>{flow.climb > 0 ? "▲" : "▼"} {Math.abs(flow.climb)} places {flow.climb > 0 ? "up" : "down"} since 3 months</div>}
        </div>
        <ReactorBlock g={g} />
      </div>
      <Stats g={g} period={period} turnRank={turnRank} />
      <div className="sm-chips">
        {chips.map((r) => <Chip key={r.s} r={r} period={period} ev={edge?.stocks[r.s]?.verdict[0]} selection={selections?.[r.s]?.selection} lead={lead} onOpen={() => onStock(r.s)} />)}
      </div>
      {mem.length > chips.length && <div className="sm-more-line" {...act(onOpen)}>+{mem.length - chips.length} more</div>}
      <div className="sm-seq" title="Money-weighted daily move of the group, last 20 sessions (right = latest)">
        <MoveBarcode seq={seq} h={26} />
      </div>
    </div>
  );
}

function ReactorBlock({ g }: { g: Group }) {
  const top = g.reactorTop ?? null; const v = top ? top[1] : null; const wd = reactorWord(v);
  return (
    <div className="rx" title={`${REACTOR_PLAIN} Dial = the busiest stock in this group (${top ? `${top[0]} ${top[1].toFixed(1)}` : "not measured"}). Number = share of the group surging.`}>
      <div className="rx-l">UNUSUAL ACTIVITY</div>
      <ReactorDial v={v} />
      <div className="rx-v"><b>{g.surgeShare == null ? "—" : `${g.surgeShare}%`}</b> <span>surging</span>{top && <span style={{ color: wd.colour }}> · top {top[0]}</span>}</div>
      <div className="rx-s">usual day 3.15 · surge 5.0+</div>
      <div className="rx-s">{g.surgeN ? <>{g.surgeN} surging &middot; <span className="up">{g.surgeAccum ?? 0} closed strong</span> &middot; <span className="down">{g.surgeDist ?? 0} closed weak</span></> : <>none surging &middot; {g.reactorN ?? 0} measured</>}</div>
    </div>
  );
}
/* Mini-bars: styleguide/22. Breadth 0-100%; volume 0-2x centred on 1x; vs market signed points, 0 centre, +-20 scale. Arrow when off scale. */
function MiniBar({ kind, v }: { kind: "breadth" | "rvol" | "rs"; v: number | null | undefined }) {
  if (v === null || v === undefined || !Number.isFinite(v)) return <div className="mb-track na" title="not available" />;
  if (kind === "breadth") return <div className="mb-track"><div className="mb-fill" style={{ width: `${Math.max(0, Math.min(100, v))}%`, background: "var(--up)" }} /></div>;
  if (kind === "rvol") { const x = (Math.max(0, Math.min(2, v)) / 2) * 100; const [l, wd] = x >= 50 ? [50, x - 50] : [x, 50 - x];
    return <div className="mb-track"><div className="mb-fill" style={{ marginLeft: `${l}%`, width: `${wd}%`, background: "var(--text)" }} /><i className="mb-center" />{v > 2 && <em>▶</em>}</div>; }
  const x = Math.max(-20, Math.min(20, v)); const [l, wd] = x >= 0 ? [50, (x / 20) * 50] : [50 + (x / 20) * 50, (-x / 20) * 50];
  return <div className="mb-track"><div className="mb-fill" style={{ marginLeft: `${l}%`, width: `${wd}%`, background: x >= 0 ? "var(--up)" : "repeating-linear-gradient(135deg, var(--down) 0 2px, var(--card) 2px 4px)" }} /><i className="mb-center" />{v > 20 ? <em>▶</em> : v < -20 ? <em className="l">◀</em> : null}</div>;
}
function Stats({ g, period, turnRank }: { g: Group; period: Period; turnRank: { L: number[]; n: number } }) {
  const w = g.win[period]; const n = w?.n ?? 0, u = w?.up ?? 0; const small = isSmallShare(n); const b = n ? (100 * u) / n : null;
  const tr = g.turnoverCr; const trk = tr !== null ? turnRank.L.indexOf(tr) + 1 : 0;
  return (
    <div className="mb-stats">
      <div className="mb-st" title={`${u} of ${n} stocks rose (${windowPhrase(period)}). Bar = share up.${small ? " Fewer than 5 stocks: hatched, not ranked." : ""}`}><label>STOCKS UP</label><output>{small ? `${u} of ${n} · n too small` : `${u} of ${n}`}</output>{small ? <div className="mb-track"><div className="mb-fill tex-hatch" style={{ width: "100%" }} /></div> : <MiniBar kind="breadth" v={b} />}</div>
      <div className="mb-st" title="Money traded today across the group. Rank among groups; no bar."><label>TRADED</label><output>{tr === null ? "—" : `₹${tr >= 10 ? fmtNum(tr, 0) : fmtNum(tr, 1)} Cr`}</output>{trk > 0 && <div className="mb-sub">#{trk} of {turnRank.n}</div>}</div>
      <div className="mb-st" title="Group (weighted by money traded) vs the Nifty 500 over 1 month, in percentage points. Centre line = level with the index; scale ±20."><label>VS NIFTY 500 1M</label><output>{g.vsMarketTw1M == null ? "—" : `${fmtPp(g.vsMarketTw1M)} pts`}</output><MiniBar kind="rs" v={g.vsMarketTw1M ?? null} /></div>
      <div className="mb-st" title="Today's volume vs the 20-day usual. Centre line = usual (1×); scale 0–2×."><label>VOLUME</label><output>{g.volumeX === null ? "—" : `${g.volumeX.toFixed(1)}× usual`}</output><MiniBar kind="rvol" v={g.volumeX} /></div>
    </div>
  );
}
/* Stock chip: style guide #08 chip + Lab #s20 glyphs top-right (max 2) + thin dot under Rs 50 L. */
function Chip({ r, period, ev, selection, lead, onOpen }: { r: Row; period: Period; ev?: string; selection?: SelectionDecision; lead?: Leaders | null; onOpen: () => void }) {
  const lx = lead?.stocks[r.s];
  const gs = glyphsFor(r).slice(0, 2);
  const tAdtv = r.thin?.adtvCr ?? null; const dot = r.thin && tAdtv !== null && tAdtv < THIN_DOT_CR;
  const five = r.seq.slice(-5); const ups = five.filter((x) => x !== null && x > 0).length;
  const evWord = ev === "EDGE" || ev === "WAIT" || ev === "CHECK" ? edgeVerdictWord(ev) : null;
  let tip = `${r.s}: ${fmtPct(r.ret[period])} over ${PERIOD_WORDS[period]} · ${ups} of 5 days up (oldest → today)`;
  if (r.reactor != null) tip += ` · unusual activity ${r.reactor}` + (r.reactorSurge ? ` (surge, closed ${r.reactorDir === "ACCUM" ? "strong" : r.reactorDir === "DIST" ? "weak" : "unclear"})` : "");
  if (r.thin && !dot) tip += ` · thin trading: about ₹${fmtNum(tAdtv, 2)} Cr a day`;
  return (
    <div className="sm-chip" title={tip + ". Click to open."} {...act(onOpen)}>
      <div className="sm-chip-topline">
        <div className="sm-chip-tag">{r.s}{evWord && <span className="sm-engine-tag" title={evWord.hover}>{evWord.body}</span>}{dot && <span className="sm-g sm-g--dot" title={`Thin trading: about ₹${fmtNum(tAdtv, 2)} Cr a day, under ₹50 lakh`} />}</div>
        <div className="id-glyphs-tr">{lx?.rsBefore && <span className="ls-chip-rs" title="RS line made a new high before the price (last 10 days)">RS↑</span>}{lx && <span className={"ls-chip-tt" + (lx.tp === 8 ? " is-full" : "")} title={ttTip(lx)}>{ttLabel(lx)}</span>}<span className="sm-glyphs">{gs.map((g) => <span key={g.kind} className={`sm-g sm-g--${g.kind}${g.muted ? " is-muted" : ""}`} title={g.tip}>{g.label}</span>)}</span></div>
      </div>
      <div className={"sm-move " + tone(r.ret[period])}>{fmtPct(r.ret[period], 1)}</div>
      <div className="sm-chip-persist" title="Last 5 days, oldest to today">{five.map((x, i) => <span key={i} className={x === null ? "is-missing" : Math.abs(x) < 0.25 ? "is-flat" : ""} style={x !== null && Math.abs(x) >= 0.25 && moveColour(x) ? { background: x < 0 ? "repeating-linear-gradient(135deg, var(--down) 0 2px, var(--card) 2px 4px)" : moveColour(x) } : undefined} title={x === null ? "no data" : fmtPct(x, 1)} />)}</div>
    </div>
  );
}

/* Emerging (NEW only; CLASSIC lives in LAB › Retired): per theme, the share up today in words, a 10-session strip, the climb with its ranking basis, the busiest stock. */
export function EmergingNew({ list, flow, incomplete = false, onOpen }: { list: Group[]; flow: Map<string, Flow>; incomplete?: boolean; onOpen: (n: string) => void }) {
  const publish = useHoverPublisher();
  return (
    <section className="em-strip" aria-label="Emerging themes" title={EM_RULE}>
      <div className="sm-flag-bar">Emerging: busier than usual and climbing the ranks · {list.length} {list.length === 1 ? "theme" : "themes"} · climbs ranked by top-stock return</div>
      <div className="em-row">
        {list.slice(0, 6).map((g) => { const f = flow.get(g.name); const w1 = g.win["1D"]; const n = w1?.n ?? 0, u = w1?.up ?? 0;
          return (
            <div key={g.name} className="em em--new" {...act(() => onOpen(g.name))} title={`${g.name}: ${shareWords(u, n, "1D")}, climbed ${f?.climb ?? 0} places from 3 months to 1 week. Click to open.`}
              onMouseEnter={() => publish(g.name, g.members ?? [])} onMouseLeave={() => publish(null)}>
              <div className="em-n">{g.name}{f?.rising && <span className="sm-stamp sm-stamp--ink em-in" title={INFLOW_RULE}>INFLOW</span>}</div>
              <div className="em-kof"><ShareBits k={u} n={n} period="1D" w={150} words /></div>
              <div className="em-cells" aria-label="last 10 sessions: stocks up each day"><HeatCells cells={up20Cells(g.up20, 10)} count={10} cellW={12} cellH={14} /></div>
              <div className="em-c up" title={CLIMB_BASIS}>{`▲ ${f?.climb ?? 0} places in 3 months`}</div>
              {g.reactorTop && <div className="em-busy" title="busiest = the stock with the highest unusual-activity score in this theme">busiest {g.reactorTop[0]}</div>}
            </div>
          ); })}
        {!list.length && <div className="sm-empty">{incomplete ? "Climbing themes are not in tonight's file yet; reload after the nightly finishes." : "No theme is both busier than usual and climbing today."}</div>}
      </div>
    </section>
  );
}

/* Emerging, CLASSIC (retired, shown in LAB › Retired): reactor dial and busiest stock per theme. Data and hovers unchanged. */
export function EmergingClassic({ list, flow, period, onOpen, mode, setMode }: { list: Group[]; flow: Map<string, Flow>; period: Period; onOpen: (n: string) => void; mode: ViewMode; setMode: (m: ViewMode) => void }) {
  return (
    <section className="em-strip" aria-label="Emerging themes (classic)" title={EM_RULE}>
      <div className="sm-flag-bar">Emerging · unusual activity + climbing the ranks · {list.length} {list.length === 1 ? "theme" : "themes"}<ViewToggle id="TD2" mode={mode} onMode={setMode} label="Emerging view" /></div>
      <div className="em-row">
        {list.slice(0, 6).map((g) => { const f = flow.get(g.name); const wd = reactorWord(g.reactorTop?.[1] ?? null); const v = g.win[period]?.tw ?? null;
          return (
            <div key={g.name} className="em" {...act(() => onOpen(g.name))} title={`${g.name}: ${g.surgeShare ?? 0}% surging, busiest ${g.reactorTop?.[0] ?? "-"} ${g.reactorTop?.[1] ?? ""} (${wd.word.toLowerCase()}), ${g.surgeN ?? 0} surging (${g.surgeAccum ?? 0} closed strong, ${g.surgeDist ?? 0} weak), climbed ${f?.climb} places from 3 months to 1 week. Click to open.`}>
              <div className="em-n">{g.name}{f?.rising && <span className="sm-stamp sm-stamp--ink em-in">INFLOW</span>}</div>
              <div className="em-main">
                <span className="em-dial"><ReactorDial v={g.reactorTop?.[1] ?? null} w={54} /></span>
                <div className="em-txt">
                  <div className="em-v" title={`${g.surgeShare ?? 0}% surging`}><b>{g.reactorTop?.[0] ?? "–"}</b></div>
                  <div title={`${g.surgeAccum ?? 0}▲ ${g.surgeDist ?? 0}▼ · ${fmtPct(v, 1)} ${period}`}><span className="em-c up">climbed {f?.climb ?? 0} places</span></div>
                </div>
              </div>
            </div>
          ); })}
        {!list.length && <div className="sm-empty">No theme is both busier than usual and climbing today.</div>}
      </div>
    </section>
  );
}

/* One ranked row: rank, name, return weighted by money traded, share up in words (hatched under 5), 20-session cells, older state word.
   A top-5 row that reads weak carries its reason in words (coherence rule 5). mode "classic" is the retired tick row (LAB › Retired). */
export function ThemeRow({ g, rank, period, flow, onOpen, mode = "new" }: { g: Group; rank: number; period: Period; flow: Flow | undefined; onOpen: () => void; mode?: ViewMode }) {
  const w = g.win[period]; const n = w?.n ?? 0, u = w?.up ?? 0;
  const seq = g.seq20tw ?? g.seq20 ?? [];
  const publish = useHoverPublisher();
  const reason = reasonLabel(u, n, rank, windowPhrase(period));
  if (mode === "new") return (
    <div className={"td-row" + (flow?.rising ? " is-rising" : "")} {...act(onOpen)} aria-label={`Open ${g.name}`}
      onMouseEnter={() => publish(g.name, g.members ?? [])} onMouseLeave={() => publish(null)}
      title={`${g.name}: ${fmtPct(w?.tw)} weighted by money traded ${windowPhrase(period)}, ${shareWords(u, n, period)}, ${g.count} stocks${flow?.rising ? ". Rising inflow: climbing the ranks since 3 months." : ""}. Click to open.`}>
      <span className="td-rk">#{rank}</span>
      <span className="td-nm">{flow?.rising && <i className="td-in" title="Money flowing in">▲</i>}{g.name}<em style={{ marginLeft: 6, fontStyle: "normal", color: "var(--ink-muted)", fontWeight: 400 }}>{g.count} stocks</em>{reason && <small className="td-reason">{reason}</small>}</span>
      <b className={"td-ret " + tone(w?.tw)}>{`${fmtPct(w?.tw)} ${windowPhrase(period)}`}</b>
      <span className="td-up"><ShareBits k={u} n={n} period={period} w={176} /></span>
      <span className="td-seq td-cells" aria-label="last 20 sessions: stocks up each session"><HeatCells cells={up20Cells(g.up20, 20)} count={n} cellW={10} cellH={14} label="stocks up each session" /></span>
      <StateStamp state={g.state} />
    </div>
  );
  return (
    <div className={"td-row" + (flow?.rising ? " is-rising" : "")} {...act(onOpen)} aria-label={`Open ${g.name}`}
      title={`${g.name}: ${fmtPct(w?.tw)} weighted by money traded ${windowPhrase(period)}, ${u} of ${n} stocks up, ${g.count} stocks${flow?.rising ? ". Rising inflow: climbing the ranks since 3 months." : ""}. Click to open.`}>
      <span className="td-rk">#{rank}</span>
      <span className="td-nm">{flow?.rising && <i className="td-in" title="Money flowing in">▲</i>}{g.name}<em style={{ marginLeft: 6, fontStyle: "normal", color: "var(--ink-muted)", fontWeight: 400 }}>{g.count} stocks</em></span>
      <b className={"td-ret " + tone(w?.tw)}>{fmtPct(w?.tw)}</b>
      <span className="td-up"><TickInline value={u} unit={1} of={n} end={`${u}/${n}`} w={118} title={`${u} of ${n} stocks up (one tick = one stock)`} /></span>
      <span className="td-seq"><MoveBarcode seq={seq} /></span>
      <StateStamp state={g.state} />
    </div>
  );
}

const HEALTH: [string, string, string][] = [
  ["r10", "10D", "Up vs down stocks, 10 days"], ["r20", "20D", "Up vs down stocks, 20 days"], ["r50", "50D", "Stocks above 50-day average"],
  ["r200", "200D", "Stocks above 200-day average"], ["nhnl", "HI-LO", "New 52-week highs vs new lows"], ["r45", "BIG", "Big movers up vs down"],
];

/* Classic rail (retired from TODAY; rendered in LAB › Retired by RetiredTodayViews). */
export function Rail({ FZ, slice, onStock, onMarket }: { FZ: FocusData | null; slice: Slice; lastDay?: Slice["mbiDays"][number] | undefined; rowsBy: Map<string, Row>; onStock: (s: string) => void; onGroup: (n: string) => void; onMarket: () => void }) {
  const MONR = useMonitor(); const [v1, setV1] = useState(() => takeLabIntent("legacy-v1"));
  const tn = (k: string) => FZ?.types.find((t) => t.k === k);
  return (
    <div className="sm-rail">
      <div className="td-rail-clock"><RegimeRailSwitch onOpen={onMarket} classic={<RegimeClock variant="full" legacy={MONR?.verdict.verdict ?? null} legacyDetail={MONR ? `${MONR.verdict.inputs.filter((i) => i.ok).length}/4 breadth checks` : null} onOpen={onMarket} />} /></div>
      <details className="td-legacy"><summary>Legacy market checks &middot; {MONR ? legacyVerdictFace(MONR.verdict.verdict) : "…"}</summary><MarketLine onOpen={onMarket} /></details>
      <details className="td-v1" open={v1} onToggle={(e) => setV1((e.currentTarget as HTMLDetailsElement).open)}><summary title="The v1 gates are retired by the evidence. The snipe table on COMMAND replaces them.">Legacy (v1): Focus zone and Advisor <EvidenceBadge id="generic_pullback" /></summary>
      {v1 && (<>
      <div className="sm-rail-block">
        {!FZ ? <div className="sm-empty">Focus Zone data did not load (run web/tools/build_setups.py).</div> : (() => {
          const strict = FZ.shortlist;
          const board: Card[] = ((strict.length ? strict.map((s) => FZ.cards[s]) : (FZ.deskBoard ?? []).map((r) => FZ.cards[r.s]))).filter((c): c is Card => !!c).slice(0, strict.length ? 8 : 4);
          const fc = (c: Card, i: number) => <FocusCard key={c.s} c={c} rank={i + 1} bars={FZ.candles[c.s] ?? []} typeName={tn(c.type)?.name ?? c.type} typeExplain={tn(c.type)?.explain} w={316} session={FZ.session} onOpen={() => onStock(c.s)} />;
          return <>
            <Advisor D={FZ} onOpen={onStock} />
            <ZoneHead D={FZ} />
            <p className="ste-line">{strict.length ? `${strict.length} setups clear all 4 hard gates tonight.` : "No setup clears all 4 hard gates. The closest names are shown."}</p>
            {board.map(fc)}
            <div className="fz2-sec">Watch next · {FZ.watch.length}</div>
            <WatchNext D={FZ} onOpen={onStock} />
            <div className="sm-plain-line" style={{ marginTop: 6 }}>Same list as Setups &rarr; Act now. Analytics, not advice.</div></>;
        })()}
      </div>
      </>)}
      </details>
    </div>
  );
}

/* 19.04 net-breadth 180-degree gauge: red / grey / green arcs, blue needle. */
function HealthGauge({ v }: { v: number | null }) {
  const cx = 110, cy = 96, r = 78; const P = (a: number, rr = r): [number, number] => [cx - rr * Math.cos(Math.PI * a), cy - rr * Math.sin(Math.PI * a)];
  const arc = (a: number, b: number, c: string) => { const [x1, y1] = P(a), [x2, y2] = P(b); return <path d={`M${x1},${y1} A${r},${r} 0 0 1 ${x2},${y2}`} stroke={c} strokeWidth="16" fill="none" />; };
  const [nx, ny] = P((v ?? 50) / 100, 64);
  return (
    <svg width="220" height="122" viewBox="0 0 220 122" role="img" aria-label={`Market health ${v ?? "unknown"} of 100`}>
      {arc(0, 0.4, "var(--down)")}{arc(0.4, 0.6, "var(--ink-muted)")}{arc(0.6, 1, "var(--up)")}
      {v !== null && <line x1={cx} y1={cy} x2={nx} y2={ny} stroke="var(--text)" strokeWidth="4" />}<circle cx={cx} cy={cy} r="7" fill="var(--ink)" />
      <text x={cx} y="120" textAnchor="middle" fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="16" fontWeight="700">{v ?? "–"} / 100</text>
      <text x="22" y="116" fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fill="var(--ink-muted)">WEAK</text><text x="198" y="116" textAnchor="end" fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fill="var(--ink-muted)">STRONG</text>
    </svg>
  );
}
/* Stocks worth a look: Lab #s20 surface-4 moves row (glyphs after the name) + 19.17 sparkline with a dashed level (= price 10 sessions ago). */
function LookRow({ m, r, onStock }: { m: Move; r: Row; onStock: (s: string) => void }) {
  const gs = glyphsFor(r).slice(0, 2);
  const path = [0]; for (const x of r.seq) path.push(path[path.length - 1]! + (x ?? 0));
  const lo = Math.min(...path), hi = Math.max(...path); const Y = (v: number) => 2 + 16 * (1 - (v - lo) / (hi - lo || 1));
  const reason = m.planFamily ? "Setup forming: " + m.planFamily.toLowerCase().replace(/_/g, " ") : (m.distHi ?? -99) > -5 ? "Near its 52-week high" : (m.rs63Pctile ?? 0) >= 90 ? "Beats 90% of stocks (3 months)" : m.stageTxt ?? "";
  return (
    <div className="id-mv" title={`${m.sym}: 1W ${fmtPct(m.c7, 1)} · 1M ${fmtPct(m.c21, 1)} · 3M ${fmtPct(m.c63, 1)}${r.reactor != null ? ` · unusual activity ${r.reactor}` : ""}. Click to open.`} {...act(() => onStock(m.sym!))}>
      <span className="nm">{m.sym}</span>
      <span className="sm-glyphs">{gs.map((g) => <span key={g.kind} className={`sm-g sm-g--${g.kind}${g.muted ? " is-muted" : ""}`} title={g.tip}>{g.label}</span>)}</span>
      <svg width="64" height="20" viewBox="0 0 64 20" aria-hidden="true"><line x1="0" x2="64" y1={Y(0)} y2={Y(0)} stroke="var(--text)" strokeWidth="1.5" strokeDasharray="5 4" /><polyline points={path.map((v, i) => `${(i * 64) / (path.length - 1)},${Y(v)}`).join(" ")} fill="none" stroke="var(--ink)" strokeWidth="2" /></svg>
      <b className={tone(m.c21)}>{fmtPct(m.c21, 0)}<i> 1M</i></b>
      <span className="why">{reason}</span>
    </div>
  );
}

function PlanCard({ sym, plan, candles, onOpen }: { sym: string; plan: Plan | null; candles: Candle[]; onOpen: () => void }) {
  const lv = [plan?.entry, plan?.stop].filter((x): x is number => typeof x === "number");
  const lo = Math.min(...candles.map((c) => c[2]), ...lv), hi = Math.max(...candles.map((c) => c[1]), ...lv);
  const y = (v: number) => 2 + 36 * (1 - (v - lo) / (hi - lo || 1)); const cw = 320 / Math.max(1, candles.length);
  return (
    <div className={"sm-plan" + (plan?.withheld ? " is-withheld" : "")}>
      <div className="sm-plan-title">{sym}<span className="sm-dist-stamp">{plan?.withheld ? "ON HOLD" : `${fmtPct(plan?.distPct ?? null, 1)} TO BUY LEVEL`}</span></div>
      <svg className="sm-mini-chart" viewBox="0 0 320 40" preserveAspectRatio="none" aria-label="Last 20 days with buy and exit levels">
        {candles.map((c, i) => <rect key={i} x={i * cw + cw * 0.2} width={cw * 0.6} y={y(Math.max(c[0], c[3]))} height={Math.max(1, Math.abs(y(c[0]) - y(c[3])))} fill={c[3] >= c[0] ? "var(--up)" : "var(--down)"} opacity=".55" />)}
        {plan?.entry != null && <line x1="0" x2="320" y1={y(plan.entry)} y2={y(plan.entry)} stroke="var(--text)" strokeWidth="2" />}
        {plan?.stop != null && <line x1="0" x2="320" y1={y(plan.stop)} y2={y(plan.stop)} stroke="var(--down)" strokeWidth="2" />}
      </svg>
      {plan?.withheld
        ? <div className="sm-plan-reason">On hold &mdash; {plan.withheldReason}</div>
        : <div className="sm-plan-line">BUY &#8377;{fmtNum(plan?.entry ?? null)} &middot; EXIT &#8377;{fmtNum(plan?.stop ?? null)} &middot; {plan?.shares ?? "–"} SH &middot; RISK &#8377;{fmtNum(plan?.riskRupees ?? null, 0)}</div>}
      <button type="button" className={"sm-btn " + (plan?.withheld ? "sm-btn--secondary" : "sm-btn--primary")} onClick={onOpen}>{plan?.withheld ? "VIEW PLAN ▸" : "OPEN PLAN ▸"}</button>
    </div>
  );
}

function SeqBars({ seq }: { seq: (number | null)[] }) {
  return <span className="np-seq" aria-hidden="true">{seq.slice(-10).map((x, i) => <i key={i} className={x === null ? "" : x > 0 ? "u" : x < 0 ? "d" : ""} />)}</span>;
}

function MiniCandles({ candles, plan, w, h, labels }: { candles: Candle[]; plan: Plan | null; w: number; h: number; labels?: boolean }) {
  if (!candles.length) return <div className="np-empty">No price history.</div>;
  const lv = [plan?.entry, plan?.stop, plan?.target].filter((x): x is number => typeof x === "number");
  const lo = Math.min(...candles.map((c) => c[2]), ...lv), hi = Math.max(...candles.map((c) => c[1]), ...lv);
  const padR = labels ? 70 : 0; const cw = (w - padR) / candles.length;
  const y = (v: number) => 4 + (h - 8) * (1 - (v - lo) / (hi - lo || 1));
  const line = (v: number | null | undefined, cls: string, txt: string) => v === null || v === undefined ? null :
    <g className={cls}><rect className="np-band" x={0} width={w - padR} y={y(v) - 4} height={8} /><line x1={0} x2={w - padR} y1={y(v)} y2={y(v)} />{labels && <text x={w - padR + 4} y={y(v) - 1}><tspan x={w - padR + 4} style={{ fontWeight: 700 }}>{txt}</tspan><tspan x={w - padR + 4} dy={10}>{v.toFixed(2)}</tspan></text>}</g>;
  return (
    <svg className="np-candles" width={w} height={h} role="img" aria-label="Price chart">
      {candles.map((c, i) => { const up = c[3] >= c[0]; const x = i * cw + cw / 2;
        return <g key={i} className={up ? "u" : "d"}><line x1={x} x2={x} y1={y(c[1])} y2={y(c[2])} />
          <rect x={x - Math.max(1, cw * 0.35)} width={Math.max(1.5, cw * 0.7)} y={y(Math.max(c[0], c[3]))} height={Math.max(1, Math.abs(y(c[0]) - y(c[3])))} /></g>; })}
      {line(plan?.target, "np-lv-target", "TARGET")}{line(plan?.entry, "np-lv-entry", "BUY")}{line(plan?.stop, "np-lv-stop", "EXIT")}
    </svg>
  );
}

function NotValidated({ text }: { text: string }) {
  const [open, setOpen] = useState(false);
  return <span className="np-nv-wrap"><button type="button" className="np-nv" onClick={(e) => { e.stopPropagation(); setOpen(!open); }} aria-expanded={open}>not validated</button>
    {open && <span className="np-nv-pop" role="note">{text}</span>}</span>;
}

function Details({ summary, children }: { summary: string; children: ReactNode }) {
  return <details className="np-details"><summary>{summary}</summary><div>{children}</div></details>;
}

function DrawerHead({ title, children, onClose, small }: { title: ReactNode; children?: ReactNode; onClose: () => void; small?: boolean }) {
  return (
    <div className="sm-drawer-head">
      <span className="sm-ticker" style={small ? { fontSize: 18 } : undefined}>{title}</span>
      {children}
      <button type="button" className="sm-btn sm-btn--secondary np-close" style={{ marginLeft: "auto" }} onClick={onClose}>&#10005; CLOSE</button>
    </div>
  );
}
const mono = (size = 13, extra: CSSProperties = {}): CSSProperties => ({ fontFamily: "var(--font-mono)", fontSize: size, ...extra });

function GroupPanel({ g, flow, rowsBy, period, total, rank, session, onStock, onClose }: { g: Group; flow: Flow | undefined; rowsBy: Map<string, Row>; period: Period; total: number; rank: number; session: string; onStock: (s: string) => void; onClose: () => void }) {
  if (!g) return <div className="sm-empty">Group not found.</div>;
  const st = stateOf(g.state);
  const w = g.win[period];
  const mem = g.members.map((s) => rowsBy.get(s)).filter((r): r is Row => !!r).sort((a, b) => (b.ret[period] ?? -999) - (a.ret[period] ?? -999));
  const by3m = [...mem].sort((a, b) => (b.ret["3M"] ?? -999) - (a.ret["3M"] ?? -999));
  const inSetups = mem.filter((r) => r.setups.length).length;
  const stampCls = st.tone === "up" ? "sm-stamp--up" : st.tone === "down" ? "sm-stamp--down" : st.tone === "warn" ? "sm-stamp--warn" : "";
  const list = (rs: Row[]) => rs.slice(0, 2).map((r) => <span key={r.s}> <button type="button" className="np-link np-mono-link" onClick={() => onStock(r.s)}>{r.s}</button> <span className={tone(r.ret["3M"])}>{fmtPct(r.ret["3M"], 1)}</span></span>);
  const small = (w?.n ?? 0) < 5;
  return (
    <>
      <DrawerHead small title={<>{(g.sector ?? "").toUpperCase()} &#8250; {g.name.toUpperCase()}</>} onClose={onClose} />
      <div className="sm-drawer-body">
        <div className="sm-drawer-section">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            {rank > 0 && <span className="sm-rank sm-rank--gold" style={{ borderColor: "var(--ink)", color: "var(--ink)" }}>#{rank}</span>}
            <span className={"sm-stamp " + stampCls} title={`Older rule (1-month build): ${st.plain}`}>{st.word}</span>
            <span className={"sm-hero-num " + tone(w?.tw)} style={{ fontSize: 26 }}>{fmtPct(w?.tw)}</span>
            <span style={mono(12, { color: "var(--ink-muted)" })}>weighted by money traded, {windowPhrase(period)} &middot; leaders {fmtPct(w?.lead, 1)} &middot; {w?.upPct ?? "–"}% up &middot; spread {w?.spread != null ? w.spread.toFixed(1) : "–"} pts</span>
          </div>
          <div style={mono(12, { color: "var(--ink-muted)", marginTop: 6 })}>{g.count} stocks &middot; &#8377;{fmtNum(g.turnoverCr, 1)} Cr traded &middot; {g.volumeX === null ? "–" : g.volumeX.toFixed(1) + "×"} usual volume &middot; data {session}</div>
          <div style={{ fontSize: 13, marginTop: 6 }}>Older rule: {st.plain}</div>
          {g.count < 5 && <div className="sm-banner" style={{ marginTop: 8, marginBottom: 0 }}>n too small: only {g.count} {g.count === 1 ? "stock" : "stocks"}, read with care</div>}
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">How strong is it?</div>
          <div style={mono(13, { display: "flex", gap: 16, marginTop: 8, flexWrap: "wrap" })}>
            {(["1D", "5D", "1M", "3M", "6M"] as Period[]).map((p) => <span key={p}>{p} <span className={tone(g.win[p]?.tw)}>{fmtPct(g.win[p]?.tw, 1)}</span></span>)}
          </div>
          <div style={mono(12, { marginTop: 6 })}>vs Nifty 500: today {fmtPp(g.relTw?.["1D"] ?? null)} &middot; 1 week {fmtPp(g.relTw?.["5D"] ?? null)} &middot; 1 month {fmtPp(g.relTw?.["1M"] ?? null)} &middot; 3 months {fmtPp(g.relTw?.["3M"] ?? null)} points (weighted by money traded)</div>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Is money moving in?</div>
          <div style={mono(13, { marginTop: 8 })}>rank of {total}: 3M #{flow?.r3M ?? "–"} &#8594; 1M #{flow?.r1M ?? "–"} &#8594; 1W #{flow?.r5D ?? "–"} &#8594; today #{flow?.r1D ?? "–"}</div>
          <div style={{ marginTop: 6, display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            {flow?.rising ? <span className="sm-stamp sm-stamp--up" title={INFLOW_RULE}>&#9650; rising inflow</span> : <span className="sm-stamp">no rising-inflow signal</span>}
            {flow?.climb != null && <span className={"sm-stamp sm-stamp--outline " + tone(flow.climb)}>{flow.climb > 0 ? "▲" : flow.climb < 0 ? "▼" : "■"}{Math.abs(flow.climb)} places, 3M &#8594; 1W</span>}
          </div>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Is something unusual happening? (unusual activity: usual day 3.15, surge 5.0+)</div>
          <div style={{ display: "flex", gap: 16, alignItems: "center", marginTop: 8 }}>
            <ReactorDial v={g.reactorTop?.[1] ?? null} />
            <div style={mono(13)}>
              <div><b style={{ fontSize: 20 }}>{g.surgeShare == null ? "—" : `${g.surgeShare}%`}</b> surging <span style={{ color: "var(--ink-muted)" }}>&middot; busiest {g.reactorTop ? `${g.reactorTop[0]} ${g.reactorTop[1].toFixed(1)}` : "—"} <span style={{ color: reactorWord(g.reactorTop?.[1] ?? null).colour }}>{reactorWord(g.reactorTop?.[1] ?? null).word}</span></span></div>
              <div style={{ marginTop: 4 }}>{g.surgeN ?? 0} surging today (5.0+) &middot; <span className="up">{g.surgeAccum ?? 0} closed strong</span> &middot; <span className="down">{g.surgeDist ?? 0} closed weak</span></div>
              <div style={{ marginTop: 2, color: "var(--ink-muted)" }}>{g.surge5N ?? 0} stocks surged in the last 5 sessions &middot; {g.reactorN ?? 0} of {g.count} measured</div>
            </div>
          </div>
          {mem.some((r) => r.reactorSurge) && <div style={mono(12, { marginTop: 8 })}>SURGING&nbsp;{mem.filter((r) => r.reactorSurge).sort((a, b) => (b.reactor ?? 0) - (a.reactor ?? 0)).slice(0, 8).map((r) => <span key={r.s}> <button type="button" className="np-link np-mono-link" onClick={() => onStock(r.s)}>{r.s}</button> {r.reactor?.toFixed(1)}<span className={r.reactorDir === "ACCUM" ? "up" : r.reactorDir === "DIST" ? "down" : ""}>{r.reactorDir === "ACCUM" ? "▲" : r.reactorDir === "DIST" ? "▼" : "?"}</span></span>)}</div>}
          <div style={{ fontSize: 12, color: "var(--ink-muted)", marginTop: 6 }}>{REACTOR_PLAIN}</div>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">How many stocks are rising?</div>
          <div style={mono(13, { marginTop: 8 })}>up {w?.up ?? 0} / down {(w?.n ?? 0) - (w?.up ?? 0)} &middot; {windowPhrase(period)}</div>
          <div className="sm-breadth" style={{ margin: "8px 0" }}><div className="up-seg" style={{ width: (w?.n ? (100 * w.up) / w.n : 0) + "%" }} /><div className="down-seg" style={{ width: (w?.n ? 100 - (100 * w.up) / w.n : 100) + "%" }} /></div>
          {small && <div style={mono(12, { color: "var(--ink-muted)" })}>n too small: fewer than 5 stocks, the share is not ranked</div>}
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Who leads it?</div>
          <div style={mono(13, { marginTop: 8 })}>in setups: {inSetups} of {mem.length} stocks</div>
          <div style={mono(12, { marginTop: 8 })}>LEADERS (3M)&nbsp;{list(by3m)}</div>
          <div style={mono(12, { marginTop: 4 })}>LAGGARDS (3M)&nbsp;{list([...by3m].reverse())}</div>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Which stocks are in it?</div>
          <table className="sm-table" style={{ marginTop: 8 }}>
            <thead><tr><th>Stock</th><th>{period}</th><th>1M</th><th>3M</th><th>Last 5 days</th></tr></thead>
            <tbody>{mem.map((r) => (
              <tr key={r.s} onClick={() => onStock(r.s)} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && onStock(r.s)} style={{ cursor: "pointer" }}>
                <td><b>{r.s}</b></td><td className={tone(r.ret[period])}>{fmtPct(r.ret[period], 1)}</td>
                <td className={tone(r.ret["1M"])}>{fmtPct(r.ret["1M"], 1)}</td><td className={tone(r.ret["3M"])}>{fmtPct(r.ret["3M"], 1)}</td>
                <td><div className="sm-chip-persist" style={{ marginTop: 0, width: 70 }}>{r.seq.slice(-5).map((x, i) => <span key={i} className={x === null ? "is-missing" : Math.abs(x) < 0.25 ? "is-flat" : ""} style={x !== null && Math.abs(x) >= 0.25 ? { background: moveColour(x) } : undefined} />)}</div></td></tr>))}
            </tbody>
          </table>
        </div>
        <div className="sm-drawer-section">
          <Details summary="Details: old values and measures">
            <table className="sm-table np-small"><thead><tr><th>Period</th><th>Weighted by money traded</th><th>Leaders</th><th>Spread</th><th>Old (median)</th></tr></thead>
              <tbody>{(["1D", "3D", "5D", "7D", "14D", "1M", "3M", "6M"] as Period[]).map((p) => <tr key={p}><td>{p}</td><td>{fmtPct(g.win[p]?.tw)}</td><td>{fmtPct(g.win[p]?.lead)}</td><td>{g.win[p]?.spread != null ? `${g.win[p]!.spread!.toFixed(1)} pts` : "–"}</td><td>{fmtPct(g.win[p]?.median)}</td></tr>)}</tbody></table>
            <p className="np-small">Weighted by money traded: each stock counts by its traded value, capped at 25%. Leaders: average of the top 3 (or top 20%) stocks. Spread: top quarter minus bottom quarter. The old card value (median) is kept here only for comparison.</p>
            <p className="np-small">Older ranks: 1M #{g.legacyRank1M ?? "–"}, 3M #{g.legacyRank3M ?? "–"}. Older state code: {g.state ?? "–"}.{g.concentration ? ` Gains ${g.concentration}.` : ""}</p>
          </Details>
        </div>
      </div>
    </>
  );
}

/* Stock drawer chart: copy of the preview's sm-chart-svg (screens/03_stock_drawer.png, newsprint_screens.html #screen-03):
   512x220 viewBox, 420px plot, hollow up candles / red down candles with ink outline, 11px level bands with 2px edges,
   a faint divider at x=420 and leader-line labels (dot, bold name, value) on the right. Names follow ux_overhaul: TARGET / ENTRY / STOP. */
function DrawerChart({ candles, plan }: { candles: Candle[]; plan: Plan | null }) {
  const cs = candles.slice(-60); const PW = 420, H = 220;
  if (!cs.length) return <div className="sm-empty">No price history.</div>;
  const levels: { k: string; v: number; c: string }[] = [];
  if (plan?.target != null) levels.push({ k: "TARGET", v: plan.target, c: "var(--up)" });
  if (plan?.entry != null) levels.push({ k: "ENTRY", v: plan.entry, c: "var(--text)" });
  if (plan?.stop != null) levels.push({ k: "STOP", v: plan.stop, c: "var(--down)" });
  const lo = Math.min(...cs.map((c) => c[2]), ...levels.map((l) => l.v)), hi = Math.max(...cs.map((c) => c[1]), ...levels.map((l) => l.v));
  const y = (v: number) => 6 + (H - 12) * (1 - (v - lo) / (hi - lo || 1));
  const step = PW / cs.length, bw = Math.max(2, step * 0.62);
  // label slots: keep 24px apart, in price order
  const slots = levels.map((l) => ({ ...l, ly: Math.max(14, y(l.v)) })).sort((a, b) => a.ly - b.ly);
  for (let i = 1; i < slots.length; i++) if (slots[i]!.ly < slots[i - 1]!.ly + 24) slots[i]!.ly = slots[i - 1]!.ly + 24;
  return (
    <svg className="sm-chart-svg" viewBox="0 0 512 220" width="100%" height="200" role="img" aria-label="Price chart, last 60 days, with target, entry and stop">
      {levels.map((l) => <g key={"b" + l.k}><rect x="0" y={y(l.v) - 5.5} width={PW} height="11" fill={l.c} fillOpacity="0.14" />
        <line x1="0" y1={y(l.v) - 5.5} x2={PW} y2={y(l.v) - 5.5} stroke={l.c} strokeWidth="2" /><line x1="0" y1={y(l.v) + 5.5} x2={PW} y2={y(l.v) + 5.5} stroke={l.c} strokeWidth="2" /></g>)}
      {cs.map((c, i) => { const x = i * step + step / 2; const up = c[3] >= c[0]; const top = y(Math.max(c[0], c[3])), bot = y(Math.min(c[0], c[3]));
        return <g key={i}><line x1={x} y1={y(c[1])} x2={x} y2={y(c[2])} stroke="var(--ink)" strokeWidth="1" />
          <rect x={x - bw / 2} y={top} width={bw} height={Math.max(1, bot - top)} fill={up ? "var(--paper)" : "var(--down)"} stroke="var(--ink)" strokeWidth="1"><title>{c[5]}: open {c[0]} high {c[1]} low {c[2]} close {c[3]}</title></rect></g>; })}
      <line x1={PW} y1="0" x2={PW} y2={H} stroke="var(--ink)" strokeOpacity="0.25" />
      {slots.map((l) => <g key={"l" + l.k}><line x1={PW} y1={y(l.v)} x2="434" y2={l.ly} stroke={l.c} strokeWidth="1" /><circle cx={PW} cy={y(l.v)} r="2.5" fill={l.c} />
        <text x="438" y={l.ly - 2} fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fontWeight="700" fill={l.c}>{l.k}</text>
        <text x="438" y={l.ly + 10} fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fill={l.c}>{l.v.toFixed(2)}</text></g>)}
    </svg>
  );
}

function RiskReward({ plan, px }: { plan: Plan; px: number | null }) {
  if (plan.entry == null || plan.stop == null) return null;
  const risk = plan.entry - plan.stop; const reward = plan.target != null ? plan.target - plan.entry : null;
  const shares = plan.shares ?? 0; const W = 520;
  const lo = plan.stop, hi = plan.target ?? plan.entry + risk; const x = (v: number) => ((v - lo) / (hi - lo || 1)) * W; const xe = x(plan.entry);
  const mono10 = { fontFamily: "IBM Plex Mono, ui-monospace, monospace", fontSize: 11 };
  return (
    <div style={{ marginTop: 14 }}>
      <div style={mono(10, { color: "var(--ink-muted)", textTransform: "uppercase", marginBottom: 4 })}>Risk / reward{px != null ? <> &middot; &#9660; last close &#8377;{fmtNum(px)}</> : null}</div>
      <svg width="100%" height="52" viewBox={`0 0 ${W} 52`} aria-label="Loss if stopped versus gain at target">
        <rect x="0" y="14" width={xe} height="22" fill="var(--down)" />
        <text x={xe / 2} y="29" textAnchor="middle" fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fill={Tv.onSolid}>&minus;&#8377;{fmtNum(risk * shares, 0)} &middot; 1R</text>
        <rect x={xe} y="14" width={W - xe} height="22" fill="var(--up)" />
        {reward != null && <text x={xe + (W - xe) / 2} y="29" textAnchor="middle" fontFamily="IBM Plex Mono, ui-monospace, monospace" fontSize="11" fill={Tv.onSolid}>+&#8377;{fmtNum(reward * shares, 0)} &middot; {(reward / risk).toFixed(1)}R</text>}
        <line x1={xe} y1="14" x2={xe} y2="36" stroke="var(--ink)" strokeWidth="2" />
        {px != null && px >= lo && px <= hi && <polygon points={`${x(px)},12 ${x(px) - 5},2 ${x(px) + 5},2`} fill="var(--ink)" />}
        <text x="0" y="48" {...mono10} fill="var(--ink-muted)">STOP {plan.stop.toFixed(2)}</text>
        <text x={Math.min(Math.max(xe, 90), W - 190)} y="48" textAnchor="middle" {...mono10} fill="var(--ink-muted)">ENTRY {plan.entry.toFixed(2)}</text>
        {plan.target != null && <text x={W} y="48" textAnchor="end" {...mono10} fill="var(--ink-muted)">TARGET {plan.target.toFixed(2)}</text>}
      </svg>
    </div>
  );
}

function StockPanel({ r, sym, session, onGroup, onClose, noChart, selection }: { r: Row | undefined; sym: string; session: string; onGroup: (n: string) => void; onClose: () => void; noChart?: boolean; selection?: SelectionDecision }) {
  const [candles, setCandles] = useState<Candle[] | null>(null);
  const [cErr, setCErr] = useState(false);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    setCandles(null); setCErr(false);
    fetch(`/data/candles/${encodeURIComponent(sym)}.json`).then((x) => { if (!x.ok) throw new Error(); return x.json(); }).then(setCandles).catch(() => setCErr(true));
  }, [sym]);
  if (!r) return <><DrawerHead title={sym} onClose={onClose} /><div className="sm-empty">Stock {sym} not found.</div></>;
  const p = r.plan; const d1 = r.ret["1D"];
  const setup = (p?.pattern ?? r.setups[0] ?? "").toString();
  const selectionReady = selection?.status === "READY" && selection.eligible === true;
  const alerts = p && p.entry != null && p.stop != null ? [`${selectionReady ? "Trigger alert (ready, untested)" : "Conditional buy level"}: ₹${fmtNum(p.entry)}`, `Exit alert: ₹${fmtNum(p.stop)}`, `1R target: ₹${fmtNum(p.entry + (p.entry - p.stop))}`] : [];
  const copy = () => { const gate = selectionReady ? "READY, UNTESTED (shared selection READY): not a buy call" : `CONDITIONAL ONLY · shared selection ${selection?.status ?? "UNKNOWN"}: ${(selection?.reasons ?? ["no current shared selection record"]).slice(0, 3).join("; ")}`; const txt = `${r.s}\n${gate}\n` + alerts.map((a, i) => `${i + 1}. ${a}`).join("\n"); const fallback = () => { const ta = document.createElement("textarea"); ta.value = txt; document.body.appendChild(ta); ta.select(); let ok = false; try { ok = document.execCommand("copy"); } catch { ok = false; } ta.remove(); setCopied(ok); };
    if (navigator.clipboard) navigator.clipboard.writeText(txt).then(() => setCopied(true), fallback); else fallback(); };
  return (
    <>
      <DrawerHead title={r.s} onClose={onClose}>
        <span className="sm-price">&#8377;{fmtNum(r.px, 2)}</span>
        <span className={"sm-stamp " + (d1 != null && d1 < 0 ? "sm-stamp--down" : "sm-stamp--up")} style={{ marginLeft: "auto" }} title="Change today">{fmtPct(d1)}</span>
      </DrawerHead>
      <div className="sm-drawer-body">
        <SelectionSummary selection={selection} />
        <SharedAnalysisStock session={session} symbol={sym} />
        <div className="sm-drawer-section">
          <div style={mono(12, { color: "var(--ink-muted)" })}>{setup ? setup.toUpperCase().replace(/ /g, "_") + " · " : ""}{r.sector} &middot; {r.ind} &middot; <button type="button" className="np-link np-mono-link" onClick={() => onGroup(r.sub)}>{r.sub}</button></div>
          {noChart ? null : candles ? <DrawerChart candles={candles} plan={p} /> : cErr ? <div className="sm-empty">No price history for this stock.</div> : <div className="sm-empty" aria-busy="true">Loading chart…</div>}
          <div style={mono(12, { display: "flex", gap: 14, marginTop: 4, flexWrap: "wrap" })}>{(["1D", "5D", "1M", "3M", "6M"] as Period[]).map((w) => <span key={w}>{w} <span className={tone(r.ret[w])}>{fmtPct(r.ret[w], 1)}</span></span>)}</div>
          {p && <RiskReward plan={p} px={r.px} />}
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Why look at it?</div>
          <ul style={{ fontSize: 14, lineHeight: 1.7, margin: "8px 0 0", paddingLeft: 18 }}>
            <li>Setup: {r.setups.length ? r.setups.join(", ").toLowerCase().replace(/_/g, " ") : "none found"}</li>
            {r.rs63Pctile != null && <li>Strength: beat {Math.round(r.rs63Pctile)}% of stocks over 3 months</li>}
            {r.rmv != null && <li>Structure: price range {r.rmv < 20 ? "is tight" : "is wide"} (range score {r.rmv.toFixed(1)}; lower is tighter)</li>}
            {r.distHi != null && <li>Price is {Math.abs(r.distHi).toFixed(1)}% below its 52-week high</li>}
            {glyphsFor(r).filter((g) => g.kind !== "setup").map((g) => <li key={g.kind}><span className={`sm-g sm-g--${g.kind}${g.muted ? " is-muted" : ""}`}>{g.label}</span> {g.tip}</li>)}
            {r.hazards.map((h) => <li key={h} className="warn">Warning: {HAZARD_WORDS[h] ?? h}</li>)}
            {r.thin && <li className={(r.thin.adtvCr ?? 0) < THIN_DOT_CR ? "warn" : ""}>{(r.thin.adtvCr ?? 0) < THIN_DOT_CR ? "Warning: very thin trading" : "Thin trading"}, about ₹{fmtNum(r.thin.adtvCr, 2)} Cr a day</li>}
          </ul>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">Is something unusual happening? (unusual activity)</div>
          <div style={{ display: "flex", gap: 16, alignItems: "center", marginTop: 8 }}>
            <ReactorDial v={r.reactor} />
            <div style={mono(13)}>
              <div><b style={{ fontSize: 20 }}>{r.reactor == null ? "—" : r.reactor.toFixed(1)}</b> <span style={{ color: reactorWord(r.reactor).colour }}>{reactorWord(r.reactor).word}</span></div>
              <div style={{ marginTop: 4 }}>{r.reactorSurge ? <>Surge today &middot; <span className={r.reactorDir === "ACCUM" ? "up" : r.reactorDir === "DIST" ? "down" : ""}>{r.reactorDir === "ACCUM" ? "closed strong" : r.reactorDir === "DIST" ? "closed weak" : "close unclear"}</span>{(r.reactorStreak ?? 0) > 1 ? ` · ${r.reactorStreak} days in a row` : ""}</> : "No surge today"}</div>
            </div>
          </div>
          <div style={mono(12, { marginTop: 8 })}>SURGE DAYS (last 40 sessions, newest 10):{" "}
            {(r.reactorHist ?? []).length ? (r.reactorHist ?? []).map(([d, s, dir]) => <span key={d} className={"rx-hist " + (dir === "A" ? "up" : dir === "D" ? "down" : "")} title={`${d}: unusual activity ${s}, ${dir === "A" ? "closed strong" : dir === "D" ? "closed weak" : "close unclear"}`}>{d.slice(5)} {s}{dir === "A" ? "▲" : dir === "D" ? "▼" : "?"}</span>) : <span style={{ color: "var(--ink-muted)" }}>none</span>}
          </div>
          <div style={{ fontSize: 12, color: "var(--ink-muted)", marginTop: 6 }}>{REACTOR_PLAIN}</div>
        </div>
        <div className="sm-drawer-section">
          <div className="sm-flag-bar">What is the plan? <span style={{ float: "right", textTransform: "none" }}><NotValidated text="Plan levels come from fixed rules (pattern, stop, target). These rules have not been tested against past results." /></span></div>
          {p ? (
            <>
              {p.withheld && <div className="sm-banner" style={{ marginTop: 10, marginBottom: 0 }}>On hold &mdash; {p.withheldReason}</div>}
              <div className="sm-ticket" style={{ marginTop: 10 }}>
                <div><span className="sm-ticket-label">{selectionReady ? `${p.style ?? ""} buy at` : "Conditional entry level"} {p.entryState === "at" || p.style === "E3" ? "(limit order)" : ""}</span><span className="sm-ticket-value">&#8377;{fmtNum(p.entry)}</span></div>
                <div><span className="sm-ticket-label">Exit if below</span><span className="sm-ticket-value down">&#8377;{fmtNum(p.stop)} &middot; {fmtNum(p.stopPct, 1)}%</span></div>
                <div><span className="sm-ticket-label">Size</span><span className="sm-ticket-value" style={{ fontSize: 16 }}>{p.shares ?? "–"} sh &middot; risk &#8377;{fmtNum(p.riskRupees, 0)}</span></div>
                <div><span className="sm-ticket-label">Target</span><span className="sm-ticket-value up" style={{ fontSize: 16 }}>&#8377;{fmtNum(p.target)} &middot; {p.rr == null ? "–" : p.rr.toFixed(1) + " : 1"}</span></div>
              </div>
              {p.styleNote && <div style={{ fontSize: 13, marginTop: 8 }}>{p.styleNote}</div>}
              <Details summary="Details: plan inputs">
                <p className="np-small">Pattern: {p.pattern ?? "–"} &middot; risk {p.riskPct ?? "–"}% of &#8377;{fmtNum(p.capital, 0)} &middot; gate: {p.gate ? (p.gate.passed ? "passed" : `not passed (${p.gate.reason})`) : "–"} &middot; flags: {p.flags.join(", ") || "none"}.</p>
              </Details>
            </>
          ) : <div className="sm-empty" style={{ marginTop: 10 }}>No plan: the desk found no setup for this stock.</div>}
        </div>
        {alerts.length > 0 && (
          <div className="sm-drawer-section">
            <div className="sm-flag-bar">{selectionReady ? "Price alerts to set · ready, untested" : "Conditional levels · shared selection is not READY"}</div>
            <div style={mono(13, { marginTop: 8, display: "flex", justifyContent: "space-between", alignItems: "center" })}><span>1. {alerts[0]}</span><button type="button" className="sm-btn sm-btn--secondary np-copy" onClick={copy}>{copied ? "COPIED" : "COPY"}</button></div>
            <div style={mono(13, { marginTop: 6 })}>2. {alerts[1]}</div>
            <div style={mono(13, { marginTop: 6 })}>3. {alerts[2]}</div>
            <div className="sm-stamp sm-stamp--warn" style={{ marginTop: 10, display: "block" }}>Drop it if: close below &#8377;{fmtNum(p!.stop)} before the buy</div>
          </div>
        )}
      </div>
    </>
  );
}

/* What the words mean (drawer). Dead references removed: the BEAR/BULL mood tile and the health tiles are not on this screen. */
function Glossary() {
  const items: [string, string][] = [
    ["Weighted by money traded", "Each stock counts by the money it traded in the window, capped at 25% so one stock cannot be the group. The number on a card is this return."],
    ["Stocks up", "Share of the group's stocks that rose over the window. Under 5 stocks the bar is hatched and the words say n too small."],
    ["Busier than usual", "An emerging theme has 20% or more of its stocks surging today, or 2+ surging with strong closes at least matching weak ones."],
    ["Unusual activity and surge", "A score for trades bigger than usual and more shares taken for delivery. A usual day scores about 3.15; 5.0 or more is a surge."],
    ["Climbing and INFLOW", "The group's rank improved from 3 months to 1 month to 1 week and it climbed at least 15% of the list; at least half its stocks rose over 5 sessions, and it has 3+ stocks."],
    ["Leading / Gaining / Steady / Fading", "Older rule from the 1-month build, shown as a label only. Not computed on this screen."],
    ["Usual volume", "Today's volume against the 20-day usual. 2.0× means twice the usual."],
    ["Thin trading", "A dot marks a stock trading under ₹50 lakh a day."],
    ["Not validated", "This rule or list has not been tested against past results."],
  ];
  return <dl className="np-gloss">{items.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>;
}

/* Older views (retired): the legacy blocks are listed with their last date and render unchanged in LAB › Retired. */
function OlderViews({ session, FZSession, verdictFace, verdictSince, onNav }: { session: string; FZSession: string | null; verdictFace: string | null; verdictSince: string | null; onNav: (tab: string) => void }) {
  const rows: [string, string, string][] = [
    ["Older leaders list (v1)", "retired: no edge on pooled tests", FZSession ?? session],
    ["Legacy market checks", verdictFace ? `verdict: ${verdictFace}` : "verdict not read", verdictSince ?? session],
    ["Legacy (v1): Focus zone and Advisor", "retired by the evidence; the snipe table on COMMAND replaces it", FZSession ?? session],
    ["Classic market clock and W3 index", "legacy dip-buy model, full variant", session],
    ["Classic emerging cards and rows", "reactor dial and tick rows, replaced by the NEW views", session],
  ];
  return (
    <section className="td-older" aria-label="Older views (retired)">
      {rows.map(([name, detail, date]) => (
        <div key={name} className="td-older-row"><b>{name}</b><span>{detail}</span><span className="td-older-date">last built {formatSessionDate(date).face}</span></div>
      ))}
      <button type="button" className="sm-btn sm-btn--secondary" onClick={() => onNav("lab")}>Open in LAB › Retired ▸</button>
    </section>
  );
}
