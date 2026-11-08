import { useEffect, useMemo, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from "react";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { GatePillStrip } from "@/components/visual/GatePillStrip";
import "../today/newsprint_screens.scoped.css";
import "../today/today.css";
import "./flow.css";
import { Masthead } from "@/components/nav/MastNav";
import { formatK4Shape } from "@/lib/finetune";
import { useJsonOnce } from "@/components/viz";
import { CoilMapPanel } from "./CoilMap";
import { coilSentence, useCoil } from "@/lib/conceptCoil";
import { buildLadder, DEFAULT_LADDER, type LadderIn, type LadderOpts } from "@/lib/coilLadder";
import { CoilLadder } from "./CoilLadder";
import { EngineFilterPill, useEngFilter } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { StateCard } from "@/components/StateCard";
import { HoverTerm } from "@/components/HoverTerm";
import { breadthWord } from "@/lib/glossary";
import { stateSentence, flowTierWord, strengthWord, TIGHTEST_ZONE, breadthSentence, explainer, isTightest } from "@/lib/plain";

interface SliceRow { s: string; ind: string | null; sub: string | null; rs63Pctile: number | null; rmv: number | null; adtvCr: number | null; ret?: { "1D"?: number | null } }
interface SliceGroup { name: string; rankTrajectory?: number[]; win?: { "1D"?: { upPct?: number | null } }; up20?: [string, number | null, number | null][] }
interface SliceDoc { rows: SliceRow[]; groups: { industry: SliceGroup[] } }

/* FLOW: the coil map is the answer (hero sentence + map). The coil ladder and the strength scatter are drawers with their own controls.
   Data: setups.json flowCohort (the list), today_slice.json (true tightness score, groups), structure.json (shape words), market_state.json (weather). */

interface FlowRow {
  s: string; ind: string | null; theme: string | null; rmv: number; rmvTrue?: number | null; rvol20: number | null;
  rsPct: number | null; ti: number | null; distToPivotPct: number | null;
  pocketPivotToday: boolean; vduQuiet: boolean; tier: string | null; alphaRank: number | null;
}
interface SetupsFlow { session: string; flowCohortAsOf?: string; flowCohort?: FlowRow[]; gateBottleneck?: { tiers?: Record<string, number> }; regime?: { breadthPct?: number | null; context?: { breadthPct?: number | null } } }

const W = 880, H = 480, PAD = { l: 74, r: 24, t: 54, b: 56 };
const act = (f: () => void) => ({ role: "button" as const, tabIndex: 0, onClick: f, onKeyDown: (e: KeyboardEvent) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); f(); } } });
const TIER_ORDER: Record<string, number> = { STRICT_READY: 0, NEAR_MISS_READY: 1, FORMING_WATCH: 2, VETOED: 3 };
const HOW_TO_READ = "A darker rust block has more of its names coiled (anything not LOOSE). Each small square inside is one name: solid = tight or ultra-tight, mid grey = near, hollow = loose. A diamond marks a block with an edge case. Click a block, then hover any dot. Esc goes back.";

/* One drawer: its content mounts only when opened, so closed drawers cost nothing and print nothing. */
function FlDrawer({ title, children }: { title: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return <details className="fl-drawer" onToggle={(e) => setOpen(e.currentTarget.open)}><summary>{title}</summary>{open && children}</details>;
}

/* Screen wrapper: one hover bus per screen, so a group hovered on the ladder lights its rail rows (M2). */
export function FlowScreen(props: { onNav: (t: string) => void; onOpenSymbol: (s: string) => void }) {
  return <FlowScreenInner {...props} />;
}

function FlowScreenInner({ onNav, onOpenSymbol }: { onNav: (t: string) => void; onOpenSymbol: (s: string) => void }) {
  const [ladderOpts, setLadderOpts] = useState<LadderOpts>(DEFAULT_LADDER);
  const slice = useJsonOnce<SliceDoc>("/data/today_slice.json");
  const coil = useCoil().model;
  const marketState = usePeDoc<unknown>("market_state.json");
  const [D, setD] = useState<SetupsFlow | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [ind, setInd] = useState("");
  const [yMode, setYMode] = useState<"rs" | "rvol">("rs");
  const [primeOnly, setPrimeOnly] = useState(false);
  const [h, setH] = useState(1150);
  const [shapes, setShapes] = useState<Record<string, string[]> | null>(null);

  useEffect(() => { const f = () => setH(window.innerHeight); f(); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f); }, []);
  useEffect(() => { fetch("/data/setups.json").then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); }).then(setD).catch((e: unknown) => setErr(String(e))); }, []);

  // K4 shape word per stock from structure.json (fired detector names). Only named shapes reach the face.
  useEffect(() => {
    fetch("/data/structure.json").then((r) => (r.ok ? r.json() : null))
      .then((d: { stocks?: Record<string, { fired?: Record<string, unknown> }> } | null) => setShapes(d?.stocks ? Object.fromEntries(Object.entries(d.stocks).map(([k, v]) => [k, Object.keys(v.fired ?? {})])) : null))
      .catch(() => setShapes(null));
  }, []);
  const shapeFor = (sym: string) => { const f = shapes?.[sym]; return f && f.length ? formatK4Shape(f) : null; };
  const rows = useMemo(() => (D?.flowCohort ?? []).filter((r) => Number.isFinite(r.rmv)), [D]);
  const inds = useMemo(() => Array.from(new Set(rows.map((r) => r.ind).filter((x): x is string => !!x))).sort(), [rows]);
  /* ?eng=<SETUP_ID>: only the names that fired that teacher setup */
  const ef = useEngFilter();
  const shown = useMemo(() => rows.filter((r) => (!ind || r.ind === ind) && (!ef.syms || ef.syms.has(r.s))), [rows, ind, ef.syms]);

  /* true tightness score (today_slice.rows[].rmv, 0 to 100) by symbol. flowCohort.rmv is the 20-day average daily range in %, never used as tightness. */
  const trueRmv = useMemo(() => new Map(rows.map((r) => [r.s, r.rmvTrue ?? null] as const)), [rows]);
  const readySet = useMemo(() => new Set((D?.flowCohort ?? []).filter((r) => r.tier === "STRICT_READY").map((r) => r.s)), [D]);
  const ladderIn = useMemo<LadderIn[]>(() => (slice.data?.rows ?? []).map((r) => ({ s: r.s, ind: r.ind, sub: r.sub, rs63Pctile: r.rs63Pctile, rmv: r.rmv, adtvCr: r.adtvCr, ret1D: r.ret?.["1D"] ?? null })), [slice.data]);
  const groupRank = useMemo(() => { const m = new Map<string, number>(); for (const g of slice.data?.groups.industry ?? []) { const t = g.rankTrajectory; if (t && t.length) m.set(g.name, t[t.length - 1]!); } return m; }, [slice.data]);
  const upByGroup = useMemo(() => { const m = new Map<string, number>(); for (const g of slice.data?.groups.industry ?? []) { const u = g.win?.["1D"]?.upPct; if (u != null) m.set(g.name, u); } return m; }, [slice.data]);
  const ladder = useMemo(() => buildLadder(ladderIn, readySet, ladderOpts, groupRank, upByGroup), [ladderIn, readySet, ladderOpts, groupRank, upByGroup]);
  const sliceChecked = slice.data?.rows.length ?? 0;
  const up20ByGroup = useMemo(() => { const m = new Map<string, [string, number | null, number | null][]>(); for (const g of slice.data?.groups.industry ?? []) { if (g.up20 && g.up20.length) m.set(g.name, g.up20); } return m; }, [slice.data]);

  const dom = { lo: 0, hi: 100 };

  const yVal = (r: FlowRow) => (yMode === "rs" ? r.rsPct ?? 0 : Math.min(100, (r.rvol20 ?? 0) * 50));
  /* names beyond the axis are pinned to its edge (the hover keeps the true figure), so no dot or label can fall outside the plot and clip */
  const x = (rmv: number) => PAD.l + ((dom.hi - Math.max(dom.lo, Math.min(dom.hi, rmv))) / Math.max(1, dom.hi - dom.lo)) * (W - PAD.l - PAD.r);
  const y = (v: number) => PAD.t + (1 - Math.max(0, Math.min(100, v)) / 100) * (H - PAD.t - PAD.b);
  /* Same zone as map and KPIs: strength 85+, true tightness 15 or less. */
  const prime = (r: FlowRow) => isTightest(trueRmv.get(r.s), r.rsPct);
  /* one rule, one count: "in the zone" = inside the tightest-and-strongest zone. The sentence, the drawer control row and the labels all read litRows. */
  const litRows = useMemo(() => shown.filter(prime), [shown]);
  const pool = primeOnly ? litRows : shown;

  /* Deterministic label repulsion: keep at least 16px between two label baselines. */
  const labelled = useMemo(() => {
    const pick = [...litRows].sort((a, b) => (b.alphaRank ?? 0) - (a.alphaRank ?? 0)).slice(0, 12);
    const used: { s: string; ly: number }[] = [];
    for (const p of pick) {
      let ly = y(yVal(p));
      for (let k = 0; k < 12; k++) {
        const hit = used.some((u) => Math.abs(u.ly - ly) < 16);
        if (!hit) break;
        ly = ly + 18;
      }
      if (ly < PAD.t || ly > H - PAD.b) continue;
      /* a label is only drawn close to its own dot: beyond 24px of displacement it is dropped, never left floating far away */
      if (Math.abs(ly - y(yVal(p))) > 24) continue;
      used.push({ s: p.s, ly });
    }
    return used;
  }, [litRows, yMode, dom]);

  const table = useMemo(() => [...pool].sort((a, b) => (TIER_ORDER[a.tier ?? ""] ?? 9) - (TIER_ORDER[b.tier ?? ""] ?? 9) || (b.alphaRank ?? 0) - (a.alphaRank ?? 0)).slice(0, 16), [pool]);
  const rootStyle = { minHeight: h, maxWidth: 1600, width: "100%", margin: "0 auto" } as CSSProperties;

  if (err) return <div className="sm-root" style={rootStyle}><div className="sm-empty">Flow data did not load ({err}).</div></div>;
  if (!D) return <div className="sm-root" style={rootStyle}><div className="sm-empty" aria-busy="true">Loading flow…</div></div>;

  const breadth = D.regime?.breadthPct ?? null;

  const ladderDrawer = (
    <div className="fl-body fl-body--ladder">
      <section className="fl-chart fl-chart--ladder" aria-label="Coil ladder by group">
        <div className="fl-head"><b>Coil ladder</b><span className="ste-line">One row per group with tight, strong names. Each tick is a stock; tighter is further right.</span></div>
        <CoilLadder ladder={ladder} opts={ladderOpts} onOpts={(p) => setLadderOpts((o) => ({ ...o, ...p }))} checked={sliceChecked} total={sliceChecked}
          shape={(s) => shapeFor(s)?.face ?? null} dist={(s) => rows.find((r) => r.s === s)?.distToPivotPct ?? null} onOpenSymbol={onOpenSymbol} up20={up20ByGroup} />
      </section>
    </div>
  );

  const scatterDrawer = (
    <>
      <div className="fl-ctrl" role="group" aria-label="Strength chart options">
        <span className="fl-ctrl-count">{litRows.length} in the tightest and strongest zone · {pool.length} plotted</span>
        <select className="sm-select" aria-label="Industry" value={ind} onChange={(e) => setInd(e.target.value)}>
          <option value="">all industries</option>{inds.map((i) => <option key={i} value={i}>{i}</option>)}
        </select>
        <span className="sm-seg" role="group" aria-label="Vertical axis">
          <span data-value="rs" className={yMode === "rs" ? "is-selected" : ""} aria-pressed={yMode === "rs"} {...act(() => setYMode("rs"))}>Strength</span>
          <span data-value="rvol" className={yMode === "rvol" ? "is-selected" : ""} aria-pressed={yMode === "rvol"} {...act(() => setYMode("rvol"))}>Volume</span>
        </span>
        <label className="sm-surge-toggle"><input type="checkbox" checked={primeOnly} onChange={(e) => setPrimeOnly(e.target.checked)} /> only the tightest and strongest</label>
        {ef.eng ? <EngineFilterPill eng={ef.eng} label={ef.pill ?? undefined} onClear={() => ef.setEng(null)} /> : null}
      </div>
      <div className="fl-body">
        <section className="fl-chart" aria-label="Tightness and strength scatter">
          <div className="fl-head"><b>Tight and strong: who is closest to a coil</b><span className="ste-line">Names at the top right are tightest and still lead the market.</span></div>
          <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Tightness score against strength">
            <rect x={PAD.l} y={PAD.t} width={W - PAD.l - PAD.r} height={H - PAD.t - PAD.b} fill="var(--paper)" stroke="var(--ink)" strokeWidth="2" />
            {yMode === "rs" && <rect x={x(15)} y={PAD.t} width={W - PAD.r - x(15)} height={y(85) - PAD.t} fill="var(--card)" stroke="var(--text)" strokeWidth="1.5" strokeDasharray="4 3" />}
            <text x={W - PAD.r - 6} y={PAD.t - 30} textAnchor="end" fontSize="12" fontWeight="700" fill="var(--text)">{TIGHTEST_ZONE.body.toUpperCase()}</text>
            {[0, 25, 50, 75, 100].map((v) => (
              <g key={"y" + v}>
                <line x1={PAD.l} x2={W - PAD.r} y1={y(v)} y2={y(v)} stroke="var(--rule)" strokeWidth="1" />
                <text x={PAD.l - 8} y={y(v) + 4} textAnchor="end" fontSize="12" fill="var(--ink-muted)">{yMode === "rs" ? v : `${(v / 50).toFixed(1)}x`}</text>
              </g>
            ))}
            {[0, 15, 25, 50, 100].map((v) => (
              <text key={"x" + v} x={x(v)} y={H - PAD.b + 16} textAnchor="middle" fontSize="12" fill="var(--ink-muted)">{v}</text>
            ))}
            <text x={PAD.l} y={H - 12} fontSize="12" fill="var(--ink-muted)">← wider</text>
            <text x={(PAD.l + W - PAD.r) / 2} y={H - 12} textAnchor="middle" fontSize="12" fill="var(--ink-muted)">true tightness score (0–100)</text>
            <text x={W - PAD.r} y={H - 12} textAnchor="end" fontSize="12" fill="var(--ink-muted)">narrower →</text>
            <text x={12} y={PAD.t - 16} fontSize="12" fill="var(--ink-muted)">{yMode === "rs" ? "strength (0–100) ↑" : "× usual volume (capped at 2×), 20 sessions ↑"}</text>
            {pool.map((r) => (
              <circle key={r.s} cx={x(r.rmvTrue ?? 100)} cy={y(yVal(r))} r={prime(r) ? 5 : 3.4}
                fill={prime(r) ? "var(--text)" : r.tier === "STRICT_READY" ? "var(--up)" : "var(--ink)"} opacity={prime(r) ? 0.9 : 0.45}
                onClick={() => onOpenSymbol(r.s)} style={{ cursor: "pointer" }}>
                <title>{`${r.s} · ${r.ind ?? ""} · daily swing ${r.rmv.toFixed(1)}% · ${strengthWord(r.rsPct)} · ${flowTierWord(r.tier).body}`}</title>
              </circle>
            ))}
            {labelled.map((l) => {
              const r = litRows.find((p) => p.s === l.s)!;
              const lx = x(r.rmvTrue ?? 100), cy = y(yVal(r)), flip = lx + 8 + l.s.length * 7 > W - PAD.r;
              /* a label moved off its dot gets a 1px leader line, so it always reads as that stock's label */
              return <g key={l.s}>
                {Math.abs(l.ly - cy) > 3 && <line x1={lx} y1={cy} x2={flip ? lx - 6 : lx + 6} y2={l.ly} stroke="var(--ink)" strokeWidth="1" />}
                <text x={flip ? lx - 8 : lx + 8} y={l.ly + 4} textAnchor={flip ? "end" : "start"} fontSize="12" fontWeight="700" fill="var(--ink)" style={{ cursor: "pointer" }}
                  onClick={() => onOpenSymbol(r.s)}>{l.s}</text>
              </g>;
            })}
          </svg>
        </section>

        <aside className="fl-table" aria-label="Closest to a coil">
          <div className="fl-thead" data-rank-header><b>Ranked by setup tier, then published stock rank</b><span title="Bar = 20-session average daily swing; separate from true tightness.">daily swing</span><span title="The zone count is in the control row">top {table.length} of {pool.length} today</span>{shapes ? null : <span className="fl-shape-note" title={formatK4Shape(null).hover}>{formatK4Shape(null).face}</span>}</div>
          {table.map((r,i) => (
            <div key={r.s} className="fl-row" data-rank={i+1} data-weak={(r.rsPct ?? 0)<75 || (r.rmvTrue ?? 100)>15 || undefined} data-weak-reason={(r.rsPct ?? 0)<75 || (r.rmvTrue ?? 100)>15 ? `Ranked by setup tier, then published stock rank; ${(r.rsPct ?? 0)<75 ? "strength" : "tightness"} weak` : undefined} {...act(() => onOpenSymbol(r.s))} title={`${r.s} · ${r.ind ?? ""} · daily swing ${r.rmv.toFixed(1)}% over 20 sessions · ${strengthWord(r.rsPct)}`}>
              <span className="fl-name"><b>{r.s}</b></span>
              <span className="fl-shape" title={shapeFor(r.s)?.hover ?? ""}>{shapeFor(r.s)?.face ?? ""}</span>
              <span className="fl-rs" title={strengthWord(r.rsPct)}>{r.rsPct == null ? "–" : Math.round(r.rsPct)}</span>
              <span className="fl-bar"><em style={{ width: `${Math.max(4, Math.min(100, r.rmv * 2.2))}%` }} /></span>
              <span className="fl-sw">{r.rmv.toFixed(1)}% over 20 sessions</span>
              <span className={"fl-tier is-" + (r.tier ?? "").toLowerCase()} title={flowTierWord(r.tier).hover} style={{ opacity: 0.7, color: "var(--ink-muted)" }}>{flowTierWord(r.tier).body}</span>
              {i<5 && ((r.rsPct ?? 0)<75 || (r.rmvTrue ?? 100)>15) && <span style={{gridColumn:"1 / -1",fontSize:12}}>{`Ranked by setup tier, then published stock rank; ${(r.rsPct ?? 0)<75 ? "strength" : "tightness"} weak`}</span>}
            </div>
          ))}
          <GatePillStrip compact gates={undefined} />
        </aside>
      </div>
    </>
  );

  return (
    <div className="sm-root fl-root" style={rootStyle}>
      <Masthead current="flow" onNav={onNav} />
      <HonestyLine screen="flow" what="which strong stocks are coiling tight" doText="wait for the tight ones" />

      <div className="fl-top">
        <StateCard density="compact" pct={breadth} sessions={[]} phase={null} marketState={marketState.doc}>
          <HoverTerm term="Market state (market_state.json)" detail="The engine's market state, the same sentence the other screens print.">{stateSentence(marketState.doc)}</HoverTerm>
          <HoverTerm term="Breadth" detail="Share of liquid stocks closing above their own 50-session average. Weak below 40, mixed from 40 to 60 inclusive, strong above 60 (rounded share).">{breadth == null ? "Breadth not read" : breadthSentence(breadth)}</HoverTerm>
        </StateCard>
      </div>

      <h1 className="fl-hero">{coilSentence(coil)}</h1>
      <p className="coherence-explainer" data-explains="flow">{explainer("flow")}</p>
      <CoilMapPanel />

      <div className="fl-drawers">
        <FlDrawer title="Coil ladder by group">{ladderDrawer}</FlDrawer>
        <FlDrawer title="Tight base vs strength">{scatterDrawer}</FlDrawer>
        <FlDrawer title="How to read"><p className="fl-howto">{HOW_TO_READ}</p></FlDrawer>
      </div>
      <div className="sm-footer">Analytics tool &mdash; not investment advice and not research. Levels are computed from end-of-day public data.</div>
    </div>
  );
}
