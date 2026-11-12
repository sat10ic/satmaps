/* FLOW in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same lib functions as the classic FLOW face (lib/conceptCoil buildCoil, flowV2 stackCounts / groupRows,
   today_slice.json groups.industry up20, decision_strip.json / mood_calendar.json / market_state.json), all computed once in
   FlowScreen and handed in, so no number can differ between the looks. Drawn by question: a tile row; how much of the list is
   coiling as one stacked bar; every name on a strength-against-tightness map with the tight-and-strong corner shaded; that corner
   zoomed with every name labelled and a ranked list as sorted bars; the tightest names as small cards with real daily candles and
   the last ten sessions' range shaded; groups coiling together as bars with their tight-and-strong members as buttons, a dot per
   name and a 20-session up-share strip. The five classic drawers sit unchanged in the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { DEFINITIONS, PHASE_WORDS, breadthSentence, strengthWord, flowTierWord } from "@/lib/plain";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { coilSentence, type CoilModel, type CoilRow } from "@/lib/conceptCoil";
import { loadBars, type BarSet } from "@/lib/bars";
import { COIL_WORD } from "@/components/viz/vizCore";
import { Card, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import { FLOW_V2_EXPLAIN, FLOW_V2_STATE_TAG, FLOW_V2_WATCH, HEAT_N, dotKind, fx1, swarm, tx, type GroupRow, type Stack } from "./flowV2";
import { edgeHover, hoverOf, placeAll, specialFlag, type MoodCal, type MState, type Strip } from "./FlowV2Blocks";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./flow-clean.css";

const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const short = (iso?: string | null) => { if (!iso) return ""; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }); };
const plural = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;
const rs0 = (v: number | null) => (v == null ? "–" : String(Math.round(v)));
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" }; /* same rule as the classic band */
const CARDS0 = 6;

type Groups = { ranked: GroupRow[]; small: GroupRow | null; smallNames: string[]; smallRows: GroupRow[] };
export interface FlowCleanProps {
  ds: Strip | null; cal: MoodCal | null; ms: MState | null; marketReady: boolean; breadth: number | null;
  coil: CoilModel | null; stack: Stack | null; groups: Groups | null; verdict: string; session: string;
  px: Map<string, number>; drawers: ReactNode; onOpen: (s: string) => void; onOpenInd: (name: string) => void;
}

export function FlowClean(p: FlowCleanProps) {
  const { ds, cal, ms, coil, stack, groups, onOpen, onOpenInd } = p;
  /* market band: same inputs as the classic Band */
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const large = `${tierHeadline(router, "large")}${phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  /* answers for the tiles and titles */
  const c = coil?.counts, edges = coil?.edges ?? [];
  const notStrong = c ? c.tight - c.edges : 0;
  const ranked = groups?.ranked ?? [];
  const lead = ranked.filter((g) => g.edge > 0), most = [...lead].sort((a, b) => b.edge - a.edge)[0] ?? null, topShare = ranked[0] ?? null;
  const flag = specialFlag(coil?.asOf ?? p.session);

  return (
    <main className="dc fc" data-el="FC" data-screen="flow-clean">
      <header className="dc-head fc-head">
        <div className="fc-headl">
          <h1>Coiling stocks</h1>
          <p className="fc-hero" data-el="FC-HERO">{coilSentence(coil)}</p>
          {!p.marketReady ? <p className="dc-meta">Market read loading.</p> : !ds && !ms ? <p className="dc-meta" data-missing="1">Market read not built tonight.</p> :
            <p className="dc-meta" data-el="FC-META">{`${day(coil?.asOf ?? p.session)} close · `}<span data-el="FC-HEAD-SMALL" title={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${breadthSentence(p.breadth)} (setups.json regime.breadthPct).`}>{tierHeadline(eff, "small")}</span>{" · "}<span data-el="FC-HEAD-LARGE">{large}</span></p>}
          <p className="fc-signal" data-el="FC-VERDICT" title="No coil or tightness lane in decision_strip.json lanes, and no study of coils by market mood yet, so the proof word cannot be higher. Evidence words live in LAB.">Coil signal: <b className={/^Works/.test(p.verdict) ? "is-up" : /^Not working/.test(p.verdict) ? "is-dn" : ""}>{p.verdict}</b>{` · ${FLOW_V2_WATCH}.`}</p>
        </div>
        <div className="cc-mood fc-mood" data-el="FC-MOOD">
          <p className="cc-mood-h">{`Large-cap mood, last ${cells.length} sessions`}</p>
          {cells.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="FC-RIBBON" data-n={cells.length} role="img" aria-label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`}>
            {cells.map((x) => <i key={x.date} className={`is-${x.mood ?? "none"}${x.today ? " is-today" : ""}`} data-date={x.date} data-mood={x.mood ?? ""} title={`${day(x.date)}: ${x.mood ?? "not recorded"}${x.today ? " (today)" : ""}`} />)}
          </div> : <p className="dc-empty">Mood history not built yet.</p>}
          <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined</span></p>
        </div>
      </header>

      <div className="dc-tiles" data-el="FC-TILES">
        <Tile el="FC-T-COIL" label="Coiling today" value={c ? <>{c.coiling}<small>{` of ${c.total}`}</small></> : "–"} sub={`names on the list, tightness score ${DEFINITIONS.coiled} or less`} />
        <Tile el="FC-T-EDGE" tone="teal" label="Tight and strong" value={c ? c.edges : "–"} sub={`tight today and stronger than ${DEFINITIONS.strong} of 100 stocks over 3 months`} />
        <Tile el="FC-T-PRIME" tone="teal" label="Tightest zone" value={c ? c.prime : "–"} sub={`tight today and strength ${DEFINITIONS.tightestStrength}+ over 3 months`} />
        <Tile el="FC-T-MOST" label="Group with the most" value={most ? <>{most.edge}<small> tight and strong</small></> : "–"}
          sub={most ? <button type="button" className="fc-tbtn" data-share="label" onClick={() => onOpenInd(most.name)}>{most.name}</button> : "no group today"} />
        <Tile el="FC-T-SHARE" label="Most coiled group" value={topShare ? <>{topShare.coiling}<small>{` of ${topShare.n} coiling`}</small></> : "–"}
          sub={topShare ? <button type="button" className="fc-tbtn" data-share="label" onClick={() => onOpenInd(topShare.name)}>{topShare.name}</button> : "no group today"} />
        <Tile el="FC-T-NOTSTRONG" label="Tight, not strong yet" value={c ? notStrong : "–"} sub={`tight today, strength under ${DEFINITIONS.strong} over 3 months`} />
      </div>

      <div className="dc-grid">
        <Card el="FC-STACKC" span="is-12" title={stack ? `1 · ${stack.coiling} of ${stack.total} names are coiling today; ${stack.tightAll} are tight, ${stack.edges} of them also strong` : "1 · How much of the list is coiling?"}
          sub={<span data-explains="flow">{`Every name on the list by its tightness score today, wider at the left, tighter at the right · coiling = ${DEFINITIONS.coiled} or less, tight = ${DEFINITIONS.tight} or less, ultra tight = ${DEFINITIONS.ultra} or less`}</span>}>
          {stack && coil ? <StackBars s={stack} missing={coil.missing} /> : <p className="dc-empty">Flow list loading.</p>}
        </Card>

        <Card el="FC-ALLC" span="is-5" title={c ? `2 · ${c.edges} of the ${c.total} names sit in the tight-and-strong corner` : "2 · Where every name sits"}
          sub={`One dot per name · across = tightness score today, tighter to the right · up = strength over 3 months · shaded = tight (${DEFINITIONS.tight} or less) and strong (${DEFINITIONS.strong}+)`}>
          {coil ? <AllMap m={coil} onOpen={onOpen} /> : <p className="dc-empty">Flow list loading.</p>}
        </Card>

        <Card el="FC-EDGEC" span="is-7" title={edges.length ? `3 · ${plural(edges.length, "name is", "names are")} tight and strong; ${edges[0]!.s} is the tightest at ${fx1(edges[0]!.rmvTrue)}` : "3 · No name is both tight and strong today"}
          sub={<span data-explains="flow">{`The shaded corner, zoomed: every tight-and-strong name labelled · ring = tightest zone (tight and strength ${DEFINITIONS.tightestStrength}+ over 3 months)`}</span>}>
          {coil ? <Edges m={coil} flag={flag} onOpen={onOpen} /> : <p className="dc-empty">Flow list loading.</p>}
        </Card>

        <Card el="FC-SHORTC" span="is-12" title={edges.length >= 3 ? `4 · ${edges[0]!.s}, ${edges[1]!.s} and ${edges[2]!.s} have the narrowest daily ranges of the strong names today` : edges.length ? `4 · ${edges.map((e) => e.s).join(" and ")} on the daily chart` : "4 · No tight and strong name to chart today"}
          sub="Daily candles, last 40 sessions, tightest first · shaded band = high to low of the last 10 sessions: the range the name is coiling in">
          {coil ? <Shortlist m={coil} px={p.px} flag={flag} onOpen={onOpen} /> : <p className="dc-empty">Flow list loading.</p>}
        </Card>

        <Card el="FC-GROUPSC" span="is-12" title={lead.length && most ? `5 · ${plural(lead.length, "group holds", "groups hold")} the tight and strong names; ${most.name} has the most (${most.edge})` : "5 · No group holds a tight and strong name today"}
          sub="Bar = share of the group's names coiling today · dots = each name by tightness today, tighter to the right · strip = share of the group's stocks that rose, each of the last 20 sessions">
          {groups ? <GroupsView g={groups} onOpen={onOpen} onOpenInd={onOpenInd} /> : <p className="dc-empty">Flow list loading.</p>}
        </Card>

        <Card el="FC-MORE" span="is-12" title="Explain this screen" sub={<span className="coherence-explainer" data-el="FC-EXPLAIN" data-explains="flow">{FLOW_V2_EXPLAIN}</span>}>
          <div className="fc-drawers">{p.drawers}</div>
        </Card>
      </div>
      <p className="dc-foot">Analytics tool — not investment advice and not research. Levels are computed from end-of-day public data.</p>
    </main>
  );
}

/* ---------- 1 · the list as one stacked bar, tighter to the right; the tight-and-strong share under it ---------- */
function StackBars({ s, missing }: { s: Stack; missing: string[] }) {
  const t = Math.max(1, s.total), w = (n: number) => `${(100 * n) / t}%`;
  const segs: { k: string; n: number; word: string; hover: string }[] = [
    { k: "loose", n: s.loose, word: "loose", hover: `tightness score above ${DEFINITIONS.coiled}: not coiling` },
    { k: "near", n: s.near, word: "near", hover: `tightness score ${DEFINITIONS.tight + 0.1}–${DEFINITIONS.coiled}: coiling, not yet tight` },
    { k: "tight", n: s.tight, word: "tight", hover: `tightness score ${DEFINITIONS.ultra + 0.1}–${DEFINITIONS.tight}` },
    { k: "ultra", n: s.ultra, word: "ultra tight", hover: `tightness score ${DEFINITIONS.ultra} or less` },
  ];
  const hover = `${s.total} names on the flow list (setups.json flowCohort), today. Coiling (near or tighter) ${s.coiling}; tight or ultra-tight ${s.tightAll}; tight and strong (strength ${DEFINITIONS.strong}+) ${s.edges}; tightest zone (tight and strength ${DEFINITIONS.tightestStrength}+) ${s.prime}.${s.none ? ` No tightness score: ${s.none}.` : ""} Missing: ${missing.join("; ")}.`;
  return (
    <div className="fc-stack" data-el="FC-STACK" data-total={s.total} data-coiling={s.coiling} data-tight={s.tightAll} data-prime={s.prime} data-none={s.none} title={hover}>
      <div className="fc-sbar" role="img" aria-label={`List of ${s.total}: ${s.loose} loose, ${s.near} near, ${s.tight} tight, ${s.ultra} ultra tight`}>
        {segs.map((g) => <span key={g.k} className={`fc-seg is-${g.k}`} data-seg={g.k} data-n={g.n} style={{ width: w(g.n) }} title={`${g.word} ${g.n} of ${s.total}: ${g.hover}`} />)}
      </div>
      <div className="fc-slab" aria-hidden="true">{segs.map((g) => <span key={g.k} className={`is-${g.k}`}><i /><b>{g.n}</b>{` ${g.word}`}</span>)}</div>
      <div className="fc-ebar"><span className="fc-ebar-t"><i data-el="FC-STACK-EDGE" data-n={s.edges} style={{ width: w(s.edges) }} /></span><span className="fc-ebar-l"><b>{s.edges}</b>{` tight and strong (stronger than ${DEFINITIONS.strong} of 100 stocks over 3 months) · ${s.prime} in the tightest zone`}</span></div>
      <div className="fc-axis" aria-hidden="true"><span>← wider</span><span>{`${s.total} names · tightness today`}</span><span>tighter →</span></div>
    </div>
  );
}

/* ---------- 2 · every name: tightness across, strength up, the corner shaded ---------- */
function AllMap({ m, onOpen }: { m: CoilModel; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(500);
  const H = 330, L = 34, R = 10, T = 22, B = 40;
  const X = (v: number | null) => L + tx(v, W - L - R), Y = (v: number | null) => T + (1 - Math.max(0, Math.min(100, v ?? 0)) / 100) * (H - T - B);
  const order = useMemo(() => m.rows.map((r) => ({ r, k: dotKind(r) })).sort((a, b) => (a.k === "edge" ? 1 : 0) - (b.k === "edge" ? 1 : 0)), [m]);
  return (
    <div className="fc-map" ref={ref} data-el="FC-ALL" data-n={m.rows.length}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${m.rows.length} names by tightness today and strength over 3 months`}>
        <rect className="fc-coilz" x={X(DEFINITIONS.coiled)} y={T} width={Math.max(0, W - R - X(DEFINITIONS.coiled))} height={H - T - B} />
        <rect className="fc-corner" x={X(DEFINITIONS.tight)} y={T} width={Math.max(0, W - R - X(DEFINITIONS.tight))} height={Math.max(0, Y(DEFINITIONS.strong) - T)} />
        {[0, 25, 50, 75, 100].map((v) => <g key={v}><line className="fc-grid" x1={L} x2={W - R} y1={Y(v)} y2={Y(v)} /><text className="fc-tick" x={L - 6} y={Y(v) + 4} textAnchor="end">{v}</text></g>)}
        {[60, 40, 25, 15, 0].map((v) => <text key={v} className="fc-tick" x={X(v)} y={H - B + 16} textAnchor={v === 60 ? "start" : v === 0 ? "end" : "middle"}>{v}</text>)}
        <text className="fc-tick" x={L} y={H - 6}>← wider</text><text className="fc-tick" x={W - R} y={H - 6} textAnchor="end">tighter today →</text>
        <text className="fc-tick" x={4} y={12} data-share="label">↑ strength, 3 months</text>
        <text className="fc-ctag" x={W - R - 4} y={T + 14} textAnchor="end">{`${m.counts.edges} here`}</text>
        <text className="fc-ztag" x={X(DEFINITIONS.coiled) + 4} y={H - B - 6}>coiling</text>
        {order.map(({ r, k }) => (
          <circle key={r.s} data-sym={r.s} data-kind={k} className={`fc-dot is-${k}`} cx={X(r.rmvTrue)} cy={Y(r.rs)} r={k === "edge" ? 4.6 : 2.8} onClick={() => onOpen(r.s)}>
            <title>{`${r.s} · ${r.ind} · tightness ${fx1(r.rmvTrue)} today (${r.tight ? COIL_WORD[r.tight] : "not read"}) · ${strengthWord(r.rs)}${r.prime ? " · in the tightest zone" : ""}`}</title>
          </circle>
        ))}
      </svg>
      <p className="dc-legend fc-key"><span data-share="label"><i className="is-teal" />tight and strong</span><span><i className="fc-k-ink" />strong, not tight</span><span><i className="fc-k-hollow" />not strong</span></p>
    </div>
  );
}

/* ---------- 3 · the corner zoomed, every name labelled, then the ranked list as sorted bars ---------- */
const XT: [number, number] = [16, 6], YS: [number, number] = [74, 100]; /* the classic zoom's domain */
function Edges({ m, flag, onOpen }: { m: CoilModel; flag: string; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(640);
  const H = 300, box = { l: 34, r: W - 8, t: 20, b: H - 34 };
  const x = (v: number) => box.l + ((XT[0] - Math.max(XT[1], Math.min(XT[0], v))) / (XT[0] - XT[1])) * (box.r - box.l);
  const y = (v: number) => box.b - ((Math.max(YS[0], Math.min(YS[1], v)) - YS[0]) / (YS[1] - YS[0])) * (box.b - box.t);
  const pts = m.edges.map((e) => ({ s: e.s, x: x(e.rmvTrue ?? XT[0]), y: y(e.rs ?? YS[0]), e }));
  const labs = useMemo(() => placeAll(pts, W, H, box), [m, W]); // eslint-disable-line react-hooks/exhaustive-deps
  const notStrong = m.counts.tight - m.counts.edges;
  return (
    <div className="fc-edges" data-el="FC-EDGES" ref={ref}>
      <p className="fc-rh" data-rank-header title={`Tight = tightness score ${DEFINITIONS.tight} or less today; strong = strength ${DEFINITIONS.strong}+ over 3 months. Ring = tightest zone (strength ${DEFINITIONS.tightestStrength}+): ${m.counts.prime} names.`}>{`ranked by tightness today · ${FLOW_V2_STATE_TAG}`}</p>
      {m.edges.length > 0 && <svg className="fc-eplot" width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Tight and strong names: tightness today against strength over 3 months">
        <rect className="fc-corner" x={x(DEFINITIONS.ultra)} y={box.t} width={Math.max(0, box.r - x(DEFINITIONS.ultra))} height={Math.max(0, y(DEFINITIONS.tightestStrength) - box.t)} />
        <line className="fc-zl" x1={box.l} x2={box.r} y1={y(DEFINITIONS.tightestStrength)} y2={y(DEFINITIONS.tightestStrength)} />
        <line className="fc-zl" x1={x(DEFINITIONS.ultra)} x2={x(DEFINITIONS.ultra)} y1={box.t} y2={box.b} />
        {[16, 14, 12, 10, 8, 6].map((v) => <text key={v} className="fc-tick" x={x(v)} y={box.b + 16} textAnchor={v === 16 ? "start" : v === 6 ? "end" : "middle"}>{v}</text>)}
        {[75, 85, 95, 100].map((v) => <text key={v} className="fc-tick" x={box.l - 5} y={y(v) + 4} textAnchor="end">{v}</text>)}
        <text className="fc-tick" x={box.l} y={H - 2}>← looser · tightness today · tighter →</text>
        <text className="fc-tick" x={4} y={12} data-share="label">↑ strength, 3 months</text>
        <text className="fc-ztag" x={box.r - 4} y={box.t + 14} textAnchor="end">{`ultra tight and ${DEFINITIONS.tightestStrength}+`}</text>
        {labs.map((l) => l.lead && <line key={`l${l.s}`} className="fc-leader" x1={l.x} y1={l.y} x2={l.lx < l.x ? l.lx + l.w : l.lx} y2={l.ly + 6} />)}
        {pts.map((q) => (
          <g key={q.s} data-sym={q.s} data-prime={q.e.prime ? "1" : "0"} className="fc-ep" role="button" tabIndex={0} onClick={() => onOpen(q.s)} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onOpen(q.s); } }}>
            {q.e.prime && <circle className="fc-ring" cx={q.x} cy={q.y} r={8} />}
            <circle className="fc-dot is-edge" cx={q.x} cy={q.y} r={4.8} />
            <title>{edgeHover(q.e, flag)}</title>
          </g>
        ))}
        {labs.map((l) => <text key={`t${l.s}`} className="fc-plab" x={l.lx} y={l.ly + 10} onClick={() => onOpen(l.s)}>{l.s}</text>)}
      </svg>}
      <div className="fc-erow fc-erow-h" aria-hidden="true"><span>#</span><span>stock</span><span>tightness score today, shorter = tighter</span><span>strength, 3 months</span></div>
      <ol className="fc-elist" style={{ ["--fc-rows" as string]: Math.max(1, Math.ceil(m.edges.length / 2)) }}>
        {m.edges.map((e, i) => (
          <li key={e.s} className={`fc-erow${e.prime ? " is-prime" : ""}`} data-sym={e.s} data-rank={i + 1} data-rmv={e.rmvTrue ?? ""} data-rs={e.rs ?? ""} title={edgeHover(e, flag)}>
            <span className="fc-rk">{i + 1}</span>
            <button type="button" className="tn-sym" onClick={() => onOpen(e.s)}>{e.s}</button>
            <span className="fc-etrack"><i style={{ width: `${Math.max(3, Math.min(100, ((e.rmvTrue ?? 0) / DEFINITIONS.tight) * 100))}%` }} /><b>{fx1(e.rmvTrue)}</b></span>
            <span className="fc-strack"><i style={{ width: `${Math.max(0, Math.min(100, ((e.rs ?? 0) - 50) * 2))}%` }} /><b>{rs0(e.rs)}</b></span>
          </li>
        ))}
      </ol>
      <p className="dc-sub fc-notin" data-el="FC-NOTIN">{`Not on this list: ${notStrong} tight names that are not strong yet.`}</p>
    </div>
  );
}

/* ---------- 4 · the tightest names on real daily candles, last ten sessions' range shaded ---------- */
function useCoilBars(rows: CoilRow[], px: Map<string, number>): Record<string, BarSet | null> {
  const [m, setM] = useState<Record<string, BarSet | null>>({}); const key = rows.map((r) => `${r.s}:${px.get(r.s) ?? 0}`).join(",");
  useEffect(() => { let live = true; rows.forEach((r) => { void loadBars(r.s, px.get(r.s) ?? 0).then((b) => { if (live) setM((q) => ({ ...q, [r.s]: b })); }); }); return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return m;
}
function Shortlist({ m, px, flag, onOpen }: { m: CoilModel; px: Map<string, number>; flag: string; onOpen: (s: string) => void }) {
  const [all, setAll] = useState(false);
  const shown = all ? m.edges : m.edges.slice(0, CARDS0);
  const sets = useCoilBars(shown, px);
  if (!m.edges.length) return <p className="dc-empty">No name is both tight and strong today.</p>;
  const more = m.edges.length - CARDS0;
  return (
    <div data-el="FC-SHORT" data-n={m.edges.length} data-shown={shown.length}>
      <div className="fc-cards">{shown.map((e, i) => <CoilCard key={e.s} e={e} rank={i + 1} set={sets[e.s]} flag={flag} onOpen={onOpen} />)}</div>
      <p className="dc-legend fc-key"><span><i className="fc-k-band" />last 10 sessions’ range</span><span><i className="is-teal fc-sq" />up day</span><span><i className="fc-k-down fc-sq" />down day</span><span><i className="fc-k-ring" />tightest zone</span>
        {more > 0 && <button type="button" className="dc-ghost" data-el="FC-SHORT-MORE" onClick={() => setAll(!all)}>{all ? `show the tightest ${CARDS0} only` : `+${more} more: show all ${m.edges.length}`}</button>}</p>
    </div>
  );
}
function CoilCard({ e, rank, set, flag, onOpen }: { e: CoilRow; rank: number; set: BarSet | null | undefined; flag: string; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(200);
  const H = 96, bars = (set?.bars ?? []).slice(-40), n = bars.length, last10 = bars.slice(-10);
  const lo = n ? Math.min(...bars.map((b) => b.l)) : 0, hi = n ? Math.max(...bars.map((b) => b.h)) : 1;
  const step = n ? W / n : 1, bw = Math.max(1.5, step * 0.62), X = (i: number) => (i + 0.5) * step, Y = (v: number) => 4 + (1 - (v - lo) / (hi - lo || 1)) * (H - 8);
  const rHi = last10.length ? Math.max(...last10.map((b) => b.h)) : null, rLo = last10.length ? Math.min(...last10.map((b) => b.l)) : null;
  return (
    <div className="fc-card" data-el="FC-CARD" data-sym={e.s} data-rank={rank} data-rmv={e.rmvTrue ?? ""} data-rs={e.rs ?? ""} data-prime={e.prime ? "1" : "0"} data-kind={set?.kind ?? (set === null ? "none" : "loading")} data-bars={n} title={edgeHover(e, flag)}>
      <div className="fc-card-h"><span className="fc-rk">{rank}</span><button type="button" className="tn-sym fc-csym" onClick={() => onOpen(e.s)}>{e.s}</button>{e.prime && <i className="fc-cring" title={`tightest zone: strength ${DEFINITIONS.tightestStrength}+ and tight`} />}</div>
      <span className="fc-cind" data-share="label">{e.ind}</span>
      <div className="fc-cchart" ref={ref}>
        {n ? <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${e.s}: last ${n} daily ${set!.kind === "ohlc" ? "candles" : "close-to-close bars"}`}>
          <title>{`${e.s}: last ${n} sessions to ${day(bars[n - 1]?.t)}${set!.kind === "closes" ? " (close-to-close bars: this copy has closes only)" : ""} · source ${set!.src}${rHi != null && rLo != null ? ` · last 10 sessions ${rLo.toFixed(2)} to ${rHi.toFixed(2)}` : ""}`}</title>
          {rHi != null && rLo != null && <rect className="fc-range" x={X(n - last10.length) - step / 2} width={Math.max(0, last10.length * step)} y={Y(rHi) - 1} height={Math.max(2, Y(rLo) - Y(rHi) + 2)} />}
          {bars.map((b, i) => { const up = b.c >= b.o; return <g key={b.t} className={`dc-cdl ${up ? "is-up" : "is-down"}`}>
            {b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c) ? <line x1={X(i)} x2={X(i)} y1={Y(b.h)} y2={Y(b.l)} /> : null}
            <rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(b.o, b.c))} height={Math.max(1, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
        </svg> : set === null ? <p className="dc-empty">No daily prices in this copy.</p> : <p className="dc-empty">Loading prices…</p>}
      </div>
      <p className="fc-cnum"><span data-share="label"><b>{fx1(e.rmvTrue)}</b> tightness today</span><span data-share="label"><b>{rs0(e.rs)}</b> strength, 3 months</span></p>
      {set?.kind === "closes" && <p className="fc-cnote" data-share="label">closes only in this copy</p>}
    </div>
  );
}

/* ---------- 5 · groups coiling together ---------- */
function Strip({ g, h, r, lanes, step, onOpen }: { g: GroupRow; h: number; r: number; lanes: number; step: number; onOpen: (s: string) => void }) {
  const [ref, w] = useWidth<HTMLSpanElement>(280);
  const X = (v: number | null | undefined) => tx(v, w - 8) + 4;
  const xs = g.arr.map((c) => X(c.rmvTrue)), ln = swarm(xs, r, lanes), mid = h / 2;
  const order = g.arr.map((c, i) => ({ c, i, k: dotKind(c) })).sort((a, b) => (a.k === "edge" ? 1 : 0) - (b.k === "edge" ? 1 : 0));
  return (
    <span className="fc-gstrip" ref={ref}>
      <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${g.name}: ${g.n} names by tightness`}>
        <rect className="fc-coilz" x={X(DEFINITIONS.coiled)} y={0} width={Math.max(0, w - 4 - X(DEFINITIONS.coiled))} height={h} />
        <rect className="fc-tightz" x={X(DEFINITIONS.tight)} y={0} width={Math.max(0, w - 4 - X(DEFINITIONS.tight))} height={h} />
        <line className="fc-grid" x1={0} x2={w} y1={mid} y2={mid} />
        {order.map(({ c, i, k }) => (
          <circle key={c.s} data-sym={c.s} data-kind={k} className={`fc-dot is-${k}`} cx={xs[i]} cy={mid + ln[i]! * step} r={k === "edge" ? r + 1.2 : r} onClick={() => onOpen(c.s)}>
            <title>{`${c.s} · tightness ${fx1(c.rmvTrue)} today (${c.tight ? COIL_WORD[c.tight] : "not read"}) · ${strengthWord(c.rs)}${c.prime ? " · in the tightest zone" : ""} · ${flowTierWord(c.tier).body}`}</title>
          </circle>
        ))}
      </svg>
    </span>
  );
}
function ShareBar({ g }: { g: GroupRow }) {
  const near = g.coiling - g.tight;
  return (
    <span className="fc-share" title={`${g.coiling} of ${g.n} names coiling today: ${g.tight} tight or ultra tight, ${near} near`}>
      <span className="fc-share-t"><i className="is-tight" style={{ width: `${(100 * g.tight) / Math.max(1, g.n)}%` }} /><i className="is-near" style={{ width: `${(100 * near) / Math.max(1, g.n)}%` }} /></span>
      <b>{`${g.coiling} of ${g.n}`}</b>
    </span>
  );
}
const heatTone = (v: number | null) => (v == null ? "var(--dc-grey-soft)" : v >= 50 ? `rgba(11,154,156,${(0.12 + 0.88 * Math.min(1, (v - 50) / 50)).toFixed(2)})` : `rgba(199,119,0,${(0.12 + 0.88 * Math.min(1, (50 - v) / 50)).toFixed(2)})`);
function Heat({ g }: { g: GroupRow }) {
  if (!g.up) return <span className="fc-heat is-none" title="No 20-session up-share series for this industry (today_slice groups.industry.up20)">no series</span>;
  const cells = [...Array.from({ length: Math.max(0, HEAT_N - g.up.length) }, () => null as number | null), ...g.up];
  const dates = [...Array.from({ length: Math.max(0, HEAT_N - g.upDates.length) }, () => ""), ...g.upDates];
  return <span className="fc-heat" role="img" aria-label={`${g.name}: share of stocks up, last ${HEAT_N} sessions`}>{cells.map((v, i) => <i key={i} data-cell="1" data-v={v ?? ""} style={{ background: heatTone(v) }} title={`${g.name} ${dates[i] || "no session"}: ${v == null ? "not recorded" : `${v} of every 100 stocks rose`}`} />)}</span>;
}
function GroupsView({ g, onOpen, onOpenInd }: { g: Groups; onOpen: (s: string) => void; onOpenInd: (n: string) => void }) {
  const { ranked, small } = g;
  if (!ranked.length && !small) return <p className="dc-empty">Flow list not built tonight.</p>;
  const rankOf = new Map(ranked.map((x, i) => [x.name, i + 1]));
  const lead = ranked.filter((x) => x.edge > 0), rest = ranked.filter((x) => x.edge === 0);
  const d0 = lead.find((x) => x.upDates.length)?.upDates ?? [];
  /* how many of the lead groups rose (more than half their stocks up) each session: the same read as the classic "together" row */
  const withUp = lead.filter((x) => x.up && x.up.length);
  const cols = withUp.length ? withUp[0]!.upDates.map((d, i, arr) => { const vals = withUp.map((x) => x.up![x.up!.length - arr.length + i] ?? null); return { d, up: vals.filter((v) => v != null && v > 50).length, down: vals.filter((v) => v != null && v < 50).length, n: vals.filter((v) => v != null).length }; }) : [];
  return (
    <div className="fc-groups" data-el="FC-GROUPS" data-ranked={ranked.length} data-lead={lead.length}>
      <p className="fc-rh" data-rank-header>{`ranked by share coiling today, groups holding a tight-and-strong name first · groups of ${DEFINITIONS.minimumCount}+ names · ${FLOW_V2_STATE_TAG}`}</p>
      <div className="fc-grow fc-grow-h" aria-hidden="true"><span>group · its tight and strong names</span><span>coiling today</span><span className="fc-ax"><b>← looser</b><b>each name by tightness today</b><b>tighter →</b></span><span className="fc-hx"><b>{short(d0[0])}</b><b>stocks up, each session</b><b>{short(d0[d0.length - 1])}</b></span></div>
      <ol className="fc-glist" data-el="FC-LEAD">
        {lead.map((x) => (
          <li key={x.name} className="fc-grow" data-ind={x.name} data-lead="true" data-rank={rankOf.get(x.name)} data-share={x.share.toFixed(3)} data-n={x.n} data-coiling={x.coiling} data-edge={x.edge}
            title={hoverOf(x)}>
            <span className="fc-gn"><button type="button" className="fc-gname" data-share="label" onClick={() => onOpenInd(x.name)}>{x.name}</button>
              <span className="fc-gmem">{x.arr.filter((a) => dotKind(a) === "edge").sort((a, b) => (a.rmvTrue ?? 99) - (b.rmvTrue ?? 99)).map((a) => <button key={a.s} type="button" className="fc-chip" data-sym={a.s} onClick={() => onOpen(a.s)} title={`${a.s}: tightness ${fx1(a.rmvTrue)} today · ${strengthWord(a.rs)}`}>{a.s}</button>)}</span></span>
            <ShareBar g={x} />
            <Strip g={x} h={30} r={3.2} lanes={5} step={4.8} onOpen={onOpen} />
            <Heat g={x} />
          </li>
        ))}
        {cols.length > 0 && <li className="fc-grow fc-together" data-el="FC-TOGETHER" aria-label="How many of these groups rose each session">
          <span className="fc-gn"><b>{`All ${withUp.length} groups together`}</b></span><span /><span className="fc-tcap">how many rose ↑ or fell ↓, each session →</span>
          <span className="fc-tbars">{cols.map((k) => <span key={k.d} className="fc-tcol" data-up={k.up} data-down={k.down} title={`${k.d}: ${k.up} of ${k.n} groups had more than half their stocks up; ${k.down} had fewer than half`}>
            <i className="is-up" style={{ height: `${(k.up / Math.max(1, withUp.length)) * 50}%` }} /><i className="is-dn" style={{ height: `${(k.down / Math.max(1, withUp.length)) * 50}%` }} /></span>)}</span>
        </li>}
      </ol>
      <h3 className="dc-h3 fc-qh">{`The other ${rest.length + (small ? 1 : 0)} rows: no tight-and-strong name today · same ranking`}</h3>
      <ol className="fc-quiet" data-el="FC-QUIET">
        {rest.map((x) => (
          <li key={x.name} className="fc-qrow" data-ind={x.name} data-rank={rankOf.get(x.name)} data-share={x.share.toFixed(3)} data-n={x.n} data-coiling={x.coiling} data-edge={0}
            title={hoverOf(x)}>
            <button type="button" className="fc-gname" data-share="label" onClick={() => onOpenInd(x.name)}>{x.name}</button>
            <ShareBar g={x} />
            <Strip g={x} h={18} r={2} lanes={3} step={3.6} onOpen={onOpen} />
          </li>
        ))}
        {small && <li className="fc-qrow is-small" data-small="true" data-unranked="true" data-n={small.n} data-coiling={small.coiling} title={hoverOf(small)}>
          <span className="fc-gname is-small">{`${small.name}, under ${DEFINITIONS.minimumCount} names each, not ranked`}</span>
          <ShareBar g={small} />
          <Strip g={small} h={18} r={2} lanes={3} step={3.6} onOpen={onOpen} />
        </li>}
      </ol>
      <p className="dc-legend fc-key"><span data-share="label"><i className="is-teal" />tight and strong</span><span><i className="fc-k-ink" />strong</span><span><i className="fc-k-hollow" />not strong</span><span><i className="fc-k-zone" />{`coiling zone (${DEFINITIONS.coiled} or less)`}</span><span><i className="fc-k-tz" />{`tight (${DEFINITIONS.tight} or less)`}</span><span><i className="fc-k-up fc-sq" />more than half rose that session</span><span><i className="fc-k-dn fc-sq" />fewer than half rose</span></p>
    </div>
  );
}
