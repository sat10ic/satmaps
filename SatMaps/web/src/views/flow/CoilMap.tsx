/* NEW coil map (concept 02, "Who is coiling tight right now?"). Industries are blocks (treemap by cohort size), shaded by the share of their names that are coiled
   (anything not LOOSE). Each small square is one name: solid = tight or ultra, mid grey = near, hollow = loose. A diamond marks a block with an edge case
   (tight or ultra AND RS at or above 75). Hover a block to read it; click to open it: every name, across = true tightness (rmvTrue), up = RS percentile.
   Esc goes back. The edge-case list on the right is always visible. Source: setups.json flowCohort (adapter: lib/conceptCoil.ts). */
import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { useReducedMotion } from "motion/react";
import { hierarchy, treemap, scaleLinear, forceSimulation, forceX, forceY, forceCollide, type SimulationNodeDatum } from "d3";
import { ConceptCard } from "@/components/viz/ConceptCard";
import { useStageWidth } from "@/components/viz/useStageWidth";
import { motionClass, placeLabels, clamp, fx, LABEL_CAP, type LabelItem } from "@/lib/conceptLayout";
import { EDGE_RS, isEdge, useCoil, type CoilInd, type CoilModel, type CoilRow } from "@/lib/conceptCoil";
import { flowTierWord, strengthWord, TIGHTEST_ZONE, BOTH_TIGHT_STRONG, DEFINITIONS } from "@/lib/plain";
import { HoverTerm } from "@/components/HoverTerm";
import { COIL_WORD } from "@/components/viz/vizCore";
import { specialFlag } from "./FlowV2Blocks";
import "@/components/viz/concepts.css";

const H = 640, SIDE = 318;
const SMAX = 0.6;
const RANK: Record<string, number> = { ULTRA: 3, TIGHT: 2, NEAR: 1, LOOSE: 0 };
const fillOf = (c: CoilRow) => (c.tight === "ULTRA" ? "var(--cv-rust)" : c.tight === "TIGHT" ? "var(--cv-ink)" : c.tight === "NEAR" ? "#a79f87" : "none");
const pct = (v: number) => `${Math.round(v * 100)}%`;

type TNode = CoilInd | { children: TNode[] };
type SimNode = SimulationNodeDatum & { c: CoilRow; r: number; tx: number; ty: number; edge: boolean };

/* initialZoom (FLOW v2): an industry name clicked on the face opens this drawer already zoomed into that block */
export function CoilMapPanel({ initialZoom = null }: { initialZoom?: string | null } = {}) {
  const { model, err } = useCoil();
  if (err) return <div className="cv-root" data-el="FL-COIL">Coil map did not load ({err}).</div>;
  if (!model) return <div className="cv-root" data-el="FL-COIL" aria-busy="true">Loading the flow cohort.</div>;
  return <CoilMap model={model} initialZoom={initialZoom} />;
}

export function CoilMap({ model, width = 1100, initialZoom = null }: { model: CoilModel; width?: number; initialZoom?: string | null }) {
  const reduced = useReducedMotion() ?? false;
  const [ref, W0] = useStageWidth<HTMLDivElement>(width);
  /* narrow stage (phone): the list stacks under the map instead of forcing a 640 px map into a 390 px screen */
  const narrow = W0 > 0 && W0 < 720;
  const W = narrow ? Math.max(300, W0) : Math.max(640, W0);
  const TW = narrow ? W : W - SIDE;
  const mc = motionClass(reduced);
  const [hov, setHov] = useState<string | null>(null);
  const [zoomInd, setZoomInd] = useState<string | null>(initialZoom);
  const [hovSym, setHovSym] = useState<string | null>(null);
  const [focusSym, setFocusSym] = useState<string | null>(null);
  /* Esc leaves an open block (the How to read text promises it) */
  useEffect(() => {
    if (!zoomInd) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") { setZoomInd(null); setFocusSym(null); } };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [zoomInd]);

  const col =useMemo(() => scaleLinear<string>().domain([0, SMAX]).range(["#efeadd", "#c4501f"]).clamp(true), []);
  const cells = useMemo(() => {
    const root = hierarchy<TNode>({ children: model.inds } as TNode, (d) => ("children" in d ? d.children : undefined))
      .sum((d) => ("n" in d ? d.n : 0)).sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
    const laid = treemap<TNode>().size([TW, H]).paddingInner(3).round(true)(root);
    return laid.leaves().map((l) => ({ ...(l.data as CoilInd), x0: l.x0, y0: l.y0, x1: l.x1, y1: l.y1 }));
  }, [model, TW]);
  const byName = new Map(cells.map((c) => [c.name, c]));
  const hovCell = hov ? byName.get(hov) ?? null : null;
  const zoomCell = zoomInd ? byName.get(zoomInd) ?? null : null;

  const edgeLabel = (c: CoilRow) => `${c.s} ${fx(c.rmvTrue)}`;
  const zoomed = zoomCell != null;

  return (
    <div className="cv-root" data-el="FL-COIL">
      <div className="cv-stage" ref={ref} style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : `${TW}px ${SIDE}px` }}>
        <div className="cv-ctrl" style={{ gridColumn: narrow ? 1 : "1 / span 2" }}>
          {zoomed
            ? <button type="button" className="cv-btn" onClick={() => { setZoomInd(null); setFocusSym(null); }}>‹ All industries</button>
            : <span style={{ fontWeight: 700 }}>All industries</span>}
          {zoomed && <span style={{ fontWeight: 700 }}>{zoomCell.name} <span style={{ color: "var(--cv-mute)", fontWeight: 500 }}>(Esc to go back)</span></span>}
          <span className="cv-sp" />
          <span className="cv-legend" aria-label="Legend">
            <span><i style={{ background: col(0.6) }} />darker = more of its names are coiled</span>
            <span><i style={{ background: "var(--cv-ink)" }} />solid square = tight</span>
            <span><i style={{ background: "rgba(18,17,16,.45)" }} />grey = near</span>
            <span><i style={{ background: "none" }} />hollow = loose</span>
            <span className="coil-edge">◆ = edge case</span>
          </span>
        </div>
        <div className="cv-canvas" style={{ height: H, gridColumn: 1 } as CSSProperties}>
          {!zoomed && (
            <svg width={TW} height={H} viewBox={`0 0 ${TW} ${H}`} role="img" aria-label="Industries by share of names coiling tight">
              <defs><pattern id="coil-small-n" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="var(--cv-paper)"/><path d="M0 8L8 0" stroke="var(--cv-hair)"/></pattern></defs>
              {cells.map((c) => {
                const w = c.x1 - c.x0, h = c.y1 - c.y0;
                const dim = hov != null && hov !== c.name;
                const hot = hov === c.name;
                const maxc = Math.floor((w - 12) / 8);
                const nm = c.name.length > maxc ? `${c.name.slice(0, Math.max(3, maxc - 1))}…` : c.name;
                const sq = 6.5, gap = 2, cols = Math.max(1, Math.floor((w - 12) / (sq + gap)));
                const maxShow = Math.floor((h - 38) / (sq + gap)) * cols;
                const sorted = [...c.arr].sort((a, b) => (RANK[b.tight ?? "LOOSE"] ?? 0) - (RANK[a.tight ?? "LOOSE"] ?? 0) || (a.rmvTrue ?? 0) - (b.rmvTrue ?? 0));
                const big = w > 90 && h > 40;
                return (
                  <g key={c.name} data-share={c.share} data-n={c.n} data-unranked={c.n < DEFINITIONS.minimumCount || undefined} data-cv-move transform={`translate(${c.x0},${c.y0})`} opacity={dim ? 0.4 : 1} style={{ cursor: "zoom-in" }}
                    onMouseEnter={() => setHov(c.name)} onMouseLeave={() => setHov((h0) => (h0 === c.name ? null : h0))} onClick={() => { setHov(null); setZoomInd(c.name); }}>
                    <title>{`${c.name}: ${c.coiling} of ${c.n} coiling today${c.n < DEFINITIONS.minimumCount ? "; n too small, unranked" : ""}`}</title>
                    <rect width={w} height={h} fill={c.n < DEFINITIONS.minimumCount ? "url(#coil-small-n)" : col(c.share)} stroke="var(--cv-ink)" strokeWidth={1.2} strokeDasharray={c.n < DEFINITIONS.minimumCount ? "3 2" : undefined} data-cv-fade
                      transform={hot ? "translate(-3,-3)" : undefined} />
                    {big ? (
                      <>
                        <text x={7} y={16} style={{ font: "700 12px var(--cv-sans)" }}>{nm}</text>
                        <text x={7} y={29} style={{ font: "400 12px var(--cv-mono)", fill: "var(--cv-ink-2)" }}>{c.n < DEFINITIONS.minimumCount ? "n too small" : w > 165 ? `${c.coiling}/${c.n} coiling today` : `${c.coiling}/${c.n} today`}</text>
                        {h - 38 >= (sq + gap) * Math.min(Math.ceil(c.n / cols), 2) + 4 && sorted.slice(0, maxShow).map((s, i) => (
                          <rect key={s.s} x={7 + (i % cols) * (sq + gap)} y={37 + Math.floor(i / cols) * (sq + gap)} width={sq} height={sq}
                            fill={RANK[s.tight ?? "LOOSE"]! >= 2 ? "var(--cv-ink)" : s.tight === "NEAR" ? "rgba(18,17,16,.45)" : "none"} stroke="rgba(18,17,16,.55)" strokeWidth={0.8} />
                        ))}
                      </>
                    ) : w > 26 && h > 22 ? (
                      <text x={4} y={13} style={{ font: "700 12px var(--cv-sans)" }}>{c.name.slice(0, Math.max(2, Math.floor((w - 6) / 7)))}</text>
                    ) : null}
                  </g>
                );
              })}
            </svg>
          )}
          {!zoomed && hovCell && (() => {
            const cx = (hovCell.x0 + hovCell.x1) / 2, cy = (hovCell.y0 + hovCell.y1) / 2;
            const tops = [...hovCell.arr].sort((a, b) => (a.rmvTrue ?? 99) - (b.rmvTrue ?? 99)).slice(0, 3);
            return (
              <ConceptCard ax={hovCell.x1} ay={cy} boxW={TW} boxH={H} w={262} h={230} gap={10} rightLimit={TW} testId={hovCell.name}>
                <h4>{hovCell.name}<span className={"cv-tag" + (hovCell.share >= 0.35 ? " dark" : "")}>{pct(hovCell.share)} coiling</span></h4>
                <div className="cv-sub">{hovCell.n} names on the list{hovCell.n < DEFINITIONS.minimumCount ? " (thin sample)" : ""}</div>
                <dl className="cv-dl">
                  <dt>Coiling (near or tighter)</dt><dd>{hovCell.coiling} of {hovCell.n}</dd>
                  <dt>Tight or ultra-tight</dt><dd>{hovCell.tight}</dd>
                  <dt>In the tightest zone</dt><dd>{hovCell.prime}</dd>
                  <dt>Median tightness score</dt><dd>{fx(hovCell.med)}</dd>
                  <dt>Median strength</dt><dd>{fx(hovCell.medRs, 0)} of 100</dd>
                  <dt>Tightest and strongest</dt><dd>{hovCell.edge.length ? hovCell.edge.map((e) => e.s).join(", ") : "none"}</dd>
                </dl>
                <div className="cv-lst"><div className="cv-h">Tightest</div>{tops.map((t) => <div key={t.s} className="cv-r"><span>{t.s}</span><span>{fx(t.rmvTrue)} · {t.tight ?? "missing"}</span></div>)}</div>
                <div className="cv-note" style={{ color: "var(--cv-mute)" }}>Click to open</div>
              </ConceptCard>
            );
          })()}
          {zoomed && <CoilZoom model={model} cell={zoomCell} W={TW} H={H} hovSym={hovSym} setHovSym={setHovSym} focusSym={focusSym} mc={mc} />}
        </div>
        <aside className="cv-list" style={{ width: narrow ? "100%" : SIDE, height: narrow ? "auto" : H, gridColumn: narrow ? 1 : 2, gridRow: narrow ? 3 : 2, borderLeft: narrow ? undefined : "1.5px solid var(--cv-ink)" }} aria-label="Tightest and strongest">
          <h3><HoverTerm term="Missing from this list" detail={model.missing.length ? `Missing: ${model.missing.join("; ")}.` : "Nothing missing."}>{model.counts.total} names on the flow list</HoverTerm></h3>
          <div className="cv-sub">list as of {model.asOf ?? "missing"}</div>
          <div className="cv-kpis">
            <div><b>{model.counts.coiling}</b>coiling (near or tighter)</div>
            <div><b>{model.counts.tight}</b>tight or ultra-tight</div>
            <div><b>{model.counts.prime}</b>in the tightest zone</div>
            <div><b>{model.counts.edges}</b>{BOTH_TIGHT_STRONG.body}</div>
          </div>
          <h3 style={{ color: "var(--cv-rust)" }}>Tightest and strongest</h3>
          <div className="cv-sub" data-rank-header>Ranked by tightness today; strength {EDGE_RS}+ over 3 months.</div>
          {model.edges.map((e) => (
            <button type="button" key={e.s} className={"cv-edge" + (focusSym === e.s || hov === e.ind ? " is-on" : "")}
              onMouseEnter={() => { if (!zoomed) setHov(e.ind); }} onMouseLeave={() => { if (!zoomed) setHov(null); }}
              onClick={() => { setHov(null); setFocusSym(e.s); setZoomInd(e.ind); }}>
              <span className="cv-s">{e.s}</span> <span className="cv-i">{e.ind}</span>
              <div className="cv-m">tightness {fx(e.rmvTrue)} ({e.tight ? COIL_WORD[e.tight] : "missing"}) · {strengthWord(e.rs)}{e.prime ? " · in the tightest zone" : ""}</div>
            </button>
          ))}
          {!model.edges.length && <div className="cv-sub">No name is both tight and strong (stronger than {EDGE_RS} of 100) today.</div>}
          <div className="cv-sub" style={{ marginTop: 14 }}>Not on this list: loose names, and tight names that are not strong enough ({model.counts.tight - model.counts.edges}).</div>
        </aside>
      </div>
    </div>
  );
}

/* the open block: every name of the industry at its true tightness (across) and RS percentile (up), ringed when prime, ringed dashed when an edge case */
function CoilZoom({ model, cell, W, H, hovSym, setHovSym, focusSym, mc }: {
  model: CoilModel; cell: CoilInd; W: number; H: number; hovSym: string | null; setHovSym: (s: string | null) => void; focusSym: string | null; mc: string;
}) {
  const L = 64, R = 36, top = 118, bot = H - 60;
  const mx = Math.max(1, ...cell.arr.map((c) => c.rmvTrue ?? 0));
  const sx = scaleLinear().domain([0, Math.ceil((mx + 2) / 5) * 5]).range([L, W - R]);
  const syy = scaleLinear().domain([0, 100]).range([bot - 14, top + 34]);
  const rscale = scaleLinear().domain([0, 100]).range([5, 12]);
  const bnd = model.bnd ?? [sx.domain()[1]! / 6, sx.domain()[1]! / 3, sx.domain()[1]! / 2];
  const nodes = useMemoNodes(cell.arr, sx, syy, rscale, top, bot, L, W - R);
  const labelItems: LabelItem[] = nodes.filter((d) => d.c.s === focusSym || d.tight5 || d.edge).map((d) => ({ id: d.c.s, x: d.x, y: d.y, r: d.r + (d.edge ? 8 : 3), w: `${d.c.s} ${fx(d.c.rmvTrue)}`.length * 6.4 + 4, h: 13 }));
  const labels = placeLabels(labelItems, W - 4, bot - 4, top + 20, LABEL_CAP);
  const hovered = hovSym ? nodes.find((n) => n.c.s === hovSym) ?? null : null;
  const bands: [number, number, string][] = [[0, bnd[0], "ultra tight"], [bnd[0], bnd[1], "tight"], [bnd[1], bnd[2], "near"], [bnd[2], sx.domain()[1]!, "loose"]];
  return (
    <>
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${cell.name}: names by tightness and relative strength`} className={mc}>
      <text x={L} y={40} style={{ font: "700 30px var(--cv-sans)", letterSpacing: "-0.025em" }}>{cell.name}</text>
      <text className="cv-ttl" x={L} y={62}>{cell.n} names · {cell.coiling} coiling · {cell.tight} tight or ultra-tight · {cell.prime} in the tightest zone · median strength {fx(cell.medRs, 0)}</text>
      {bands.map(([a, b, name], i) => (a < sx.domain()[1]! && <g key={name}>
        <rect x={sx(a)} width={Math.max(0, Math.min(sx(b), W - R) - sx(a))} y={top} height={bot - top} fill={i % 2 ? "rgba(18,17,16,.035)" : "rgba(18,17,16,.075)"} />
        <text className="cv-ttl" x={sx(a) + 6} y={top + 14}>{name}</text>
      </g>))}
      <rect x={sx(0)} y={syy(100) - 12} width={sx(bnd[1]) - sx(0)} height={syy(EDGE_RS) - syy(100) + 12} fill="rgba(179,67,31,.07)" stroke="var(--cv-rust)" strokeDasharray="5 3" strokeWidth={1.2} />
      <text className="cv-ttl" x={sx(0) + 6} y={syy(EDGE_RS) - 4} style={{ fill: "var(--cv-rust)" }}>BOTH TIGHT AND STRONG</text>
      {[0, 25, 50, 75, 100].map((v) => <g key={v}><line x1={L} x2={W - R} y1={syy(v)} y2={syy(v)} stroke="var(--cv-hair)" strokeDasharray="2 3" /><text x={L - 8} y={syy(v) + 3} textAnchor="end" fontSize={12} fill="var(--cv-mute)">{v}</text></g>)}
      {sx.ticks(11).map((v) => <text key={"x" + v} x={sx(v)} y={bot + 16} textAnchor="middle" fontSize={12} fill="var(--cv-mute)">{v}</text>)}
      <text className="cv-ttl" x={(L + W - R) / 2} y={H - 16} textAnchor="middle">ACROSS: tightness score (lower = tighter) · UP: strength (stronger than N of 100) · RING = in the tightest zone</text>
      <text className="cv-ttl" transform={`translate(14,${(top + bot) / 2}) rotate(-90)`} textAnchor="middle">STRENGTH (up = stronger)</text>
      {cell.edge.length > 0 && (
        <g>
          <rect x={W - R - 330} y={22} width={330} height={18 + cell.edge.length * 14} fill="var(--cv-paper)" stroke="var(--cv-rust)" strokeWidth={1.5} />
          <text className="cv-ttl" x={W - R - 322} y={36} style={{ fill: "var(--cv-rust)" }}>BOTH TIGHT AND STRONG (strength {EDGE_RS}+)</text>
          {cell.edge.map((e, i) => <text key={e.s} x={W - R - 322} y={52 + i * 14} style={{ font: "500 11px var(--cv-mono)" }}>{e.s} tightness {fx(e.rmvTrue)} · strength {fx(e.rs, 0)}</text>)}
        </g>
      )}
      {nodes.map((d) => (
        <g key={d.c.s} data-cv-move transform={`translate(${d.x},${d.y})`} opacity={hovered && hovered.c.s !== d.c.s ? 0.22 : 1}
          onMouseEnter={() => setHovSym(d.c.s)} onMouseLeave={() => setHovSym(null)}>
          <circle r={d.r * (hovered?.c.s === d.c.s ? 1.25 : 1)} fill={fillOf(d.c)} stroke="var(--cv-ink)" strokeWidth={1.3} pointerEvents="all" />
          {d.c.prime && <circle r={d.r + 3.5} fill="none" stroke="var(--cv-ink)" strokeWidth={1.2} />}
          {d.edge && <circle r={d.r + 7} fill="none" stroke="var(--cv-rust)" strokeWidth={2} strokeDasharray="3 2" />}
        </g>
      ))}
      {labels.map((l) => {
        const d = labelItems.find((i) => i.id === l.id)!;
        const node = nodes.find((n) => n.c.s === l.id)!;
        return <text key={"l" + l.id} className="cv-halo" x={l.x} y={l.y + 10} fontSize={12} fontWeight={700} style={{ fill: node.edge ? "var(--cv-rust)" : "var(--cv-ink)" }}>{`${d.id} ${fx(node.c.rmvTrue)}`}</text>;
      })}
    </svg>
      {hovered && (
        <ConceptCard ax={hovered.x} ay={hovered.y} boxW={W} boxH={H} w={262} h={210} gap={hovered.r + 16} testId={hovered.c.s}>
          <h4>{hovered.c.s}<span className={"cv-tag" + (RANK[hovered.c.tight ?? "LOOSE"]! >= 2 ? " dark" : "")}>{hovered.c.tight ?? "missing"}</span></h4>
          <div className="cv-sub">{hovered.c.theme ?? "theme missing"}</div>
          <dl className="cv-dl">
            <dt>Tightness score (0 to 100)</dt><dd>{fx(hovered.c.rmvTrue)}</dd>
            <dt>In the tightest zone</dt><dd>{hovered.c.prime ? "yes" : "no"}</dd>
            <dt>Strength</dt><dd>{strengthWord(hovered.c.rs)}</dd>
            <dt>Volume vs 20-day usual</dt><dd>{fx(hovered.c.rvol)}x{specialFlag(model.asOf) ? " (short special session)" : ""}</dd>
            <dt>Distance to pivot</dt><dd>{hovered.c.toPivot == null ? "missing" : `${hovered.c.toPivot > 0 ? "+" : ""}${hovered.c.toPivot.toFixed(1)}%`}</dd>
            <dt>Setup</dt><dd>{flowTierWord(hovered.c.tier).body}</dd>
          </dl>
          {hovered.edge && <div className="cv-note" style={{ color: "var(--cv-rust)" }}><b>TIGHTEST AND STRONGEST</b>: tight and strong together.</div>}
        </ConceptCard>
      )}
    </>
  );
}

/* node layout for the open block: x pinned to true tightness, y to RS, collisions removed, kept inside the plot */
function useMemoNodes(arr: CoilRow[], sx: (v: number) => number, syy: (v: number) => number, rscale: (v: number) => number, top: number, bot: number, xLo: number, xHi: number) {
  return useMemo(() => {
    const base: SimNode[] = arr.map((c) => ({ c, r: rscale(c.rs ?? 0), tx: sx(c.rmvTrue ?? 0), ty: syy(c.rs ?? 0), x: 0, y: 0, edge: isEdge(c) }));
    const sim = forceSimulation(base).force("x", forceX<SimNode>((d) => d.tx).strength(1)).force("y", forceY<SimNode>((d) => d.ty).strength(0.9))
      .force("c", forceCollide<SimNode>((d) => d.r + 2.5)).stop();
    sim.tick(280);
    const tight5 = new Set([...base].sort((a, b) => (a.c.rmvTrue ?? 0) - (b.c.rmvTrue ?? 0)).slice(0, 5).map((d) => d.c.s));
    return base.map((d) => ({
      ...d, x: clamp(d.x ?? 0, xLo, xHi), y: clamp(d.y ?? 0, top + 20 + d.r, bot - 4 - d.r), tight5: tight5.has(d.c.s),
    }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [arr, sx, syy, rscale, top, bot, xLo, xHi]);
}
