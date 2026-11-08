import { HoverTerm } from "@/components/HoverTerm";
import { CandidateContext } from "@/components/CandidateContext";
import { plain, verdictWord, explainer, callWords } from "@/lib/plain";
import { hindFace, unusualRows, unusualAnswer } from "@/lib/tonight";
import { useStructure, flowHover } from "@/lib/chips";
import { CalmState as ContextState } from "@/components/foundation/CalmState";
/* NEW unusual-buying wheel (concept 04, "What is unusual tonight?"). Each unusual name is a spoke on a wheel, grouped by industry: a thick bunch of spokes in one
   industry is a cluster, and a spoke pointing in is unusual selling. Longer = more unusual. Rust = ignited, black = present, grey = building (shown with
   "+ Building"). A black band on the rim marks an industry with three or more unusual names. Hover a spoke or a cluster in the list and its industry gathers.
   Hover card: plain reason, call word (Watch / Avoid for now / Ready to buy), catalyst, day move and ADR, turnover, the six dimension bars, lifecycle and
   maturity (attention only, entry not proven), and the next session's entry and stop. Source: presence.json + decisions.json (adapter: lib/conceptPresence.ts). */
import { useMemo, useState, useId, type ReactNode } from "react";
import { arc, scaleLinear, sum } from "d3";
import { ConceptCard } from "@/components/viz/ConceptCard";
import { PickedView, useViewPick, ViewPick } from "@/components/viz/ViewPick";
import { useStageWidth } from "@/components/viz/useStageWidth";
import { clamp, dlabel, fx, sgn } from "@/lib/conceptLayout";
import { useWheel, isStrong, wheelState, type WheelItem, type WheelModel, type WheelState } from "@/lib/conceptPresence";
import { CalmState } from "@/components/foundation/CalmState";
import type { Presence } from "@/lib/presence";
import type { DecisionRow } from "@/lib/decisions";
import { PresencePanel, type PresencePanelProps } from "./PresencePanel";
import "@/components/viz/concepts.css";

const SIDE = 420;
/* the wheel is drawn in a fixed frame and scaled to its column, so a narrow COMMAND column keeps the whole wheel and stacks the list under it */
const FH = 740;
const DIM = ["V", "A", "G", "C", "F", "P"] as const;
const DIM_WORD: Record<string, string> = { V: "volume", A: "accumulation", G: "gap and late lift", C: "close location", F: "big-buyer evidence", P: "pattern" };
type Drf = (sym: string) => Pick<DecisionRow, "actionable" | "maturity" | "lifecycle_state"> | undefined;

interface Sector { ind: string; arr: WheelItem[]; strong: number; avoid: number; a0: number; a1: number }

/* Entry point: the COMMAND panel slot. NEW = the wheel (default), CLASSIC = the table panel exactly as it was. */
export function PresenceWheelPanel(props: PresencePanelProps) {
  const [building, setBuilding] = useState(false);
  const [all, setAll] = useState(false);
  const [wheelOpen, setWheelOpen] = useState(false);
  const drFor = props.drFor as Drf;
  const { model, err } = useWheel(props.P, drFor, building, !!props.stale);
  const state = wheelState({ P: props.P, failed: props.failed, err, model });
  const structure = useStructure();
  const rows = props.P ? unusualRows(props.P, props.drFor, props.stale, 999) : [];
  const details = new Map(rows.map(r => [r.sym, r.hover + flowHover(structure, r.sym)]));
  return <section className="cm-presence" data-el="C-PH-WHEEL">
    <header className="cm-answer">
      <h1>{props.P && model ? unusualAnswer(props.P, model.ready) : "Reading unusual buying…"}</h1>
      <p className="coherence-explainer" data-explains="command">{explainer("command")}</p>
      <div className="cm-entry-status">Unusual buying as an entry: <span className="cm-verdict word-pill"><HoverTerm term={rows[0]?.mt ?? "maturity unavailable"} detail={rows[0]?.hover ?? "No entry evidence available."}>{verdictWord(rows[0]?.mt, props.P?.rows[0]?.state_used)}</HoverTerm></span> · watch only</div>
      <div className="cm-hind"><HoverTerm term="Yesterday's PRESENT and IGNITED list; presence.json hindcast" detail={`${props.weights ?? ""}. ${props.replay ? `Replay of ${props.replay}.` : ""} ${props.lastGood ? `Last good decisions: ${props.lastGood}.` : ""}`}>{props.P ? hindFace(props.P.hindcast).replace(" Watch, don't chase.", "") : "Yesterday's list not read."}</HoverTerm></div>
      {props.replay && <p>Replay of {props.replay}</p>}
      {props.stale && !props.replay && props.P && props.expected && <ContextState code="E2" asOf={props.P.session} expected={props.expected} />}
    </header>
    {state === "ready" && model ? <>
      <PresenceBars model={model} all={all} onOpen={props.onOpen} />
      <button className="cm-more-btn" type="button" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "show top 10" : `show all ${model.items.filter(p => p.strong).length}`}</button>
    </> : <p role="status">{state === "error" ? "Unusual buying data did not load." : "Loading unusual buying…"}</p>}
    <details className="cm-drawer cm-wheel-drawer" onToggle={e=>setWheelOpen(e.currentTarget.open)}><summary>Wheel view</summary>{wheelOpen && <PresenceWheel model={model} state={state} failFile={props.failed ? "presence.json" : "today_slice.json"} building={building} onBuilding={setBuilding} onOpen={props.onOpen} rowDetails={details} />}</details>
  </section>;
}

/** Ranking is intentionally separate from the entry gate. Low dimensions never disappear. */
export function PresenceBars({ model, all, onOpen }: { model: WheelModel; all: boolean; onOpen?: (s: string) => void }) {
  const ranked = model.items.filter(p => p.strong).sort((a,b) => (b.exc ?? -1) - (a.exc ?? -1) || b.score - a.score || a.s.localeCompare(b.s));
  return <section className="cm-bars" aria-label="Big buyers today">
    <h2 className="rank-header" data-rank-header>Ranked by signs on today · ten checks against each stock’s own normal</h2>
    <div className={all ? "cm-bar-list is-all" : "cm-bar-list"} role="group" aria-label="Ranked stocks">
      {(all ? ranked : ranked.slice(0,10)).map((p,i) => {
        const weak = Object.entries(p.dims ?? {}).filter(([,v]) => v <= .25).map(([k]) => DIM_WORD[k] ?? k);
        const reason = weak.length ? `Ranked by signs on; ${weak.join(", ")} weak` : "";
        return <button key={p.s} type="button" className="cm-bar-row" data-act={p.call === "BUY" ? "1" : undefined} data-rank={i+1} data-weak={weak.length > 0 || undefined} data-weak-reason={reason || undefined} onClick={() => onOpen?.(p.s)} title={`${p.plain}. ${reason}. ${p.exc ?? "Not read"} of 10 signs today; score ${p.score}. ${p.maturity ?? "No decision"}. ${p.entry != null ? `Reference level ${p.entry}; stop ${p.stop}` : "No reference level"}`}>
          <b>{p.s}</b><span><span className="cm-sign-bar" aria-label={`${p.exc ?? "Not read"} of 10 signs on today`}>{Array.from({length:10},(_,k)=><i key={k} className={k < (p.exc ?? 0) ? "is-on" : ""}/>)}</span><span className="cm-dimension-bars" aria-label="Older score parts">{Object.entries(p.dims ?? {}).map(([k,v])=><meter key={k} min={0} max={1} value={v} title={`${DIM_WORD[k] ?? k}: ${v}`} />)}</span></span>
          <span>{p.exc ?? "–"}/10 today</span><span>{plain(p.tier).body}</span><span>{p.ret == null ? "move not read" : `${p.ret >= 0 ? "+" : ""}${p.ret.toFixed(1)}% today`}</span><span>{p.ind}</span><span className="cm-bar-call">{callWords(p.call === "BUY", p.call === "READY, UNTESTED", p.avoid)}<small>{Math.round(p.score*100)}/100 · older rules</small></span>
          {reason && i < 5 && <small className="cm-bar-reason">{reason}</small>}
          {all && <span className="cm-bar-context"><CandidateContext sym={p.s}/></span>}
        </button>;
      })}
    </div>
  </section>;
}

export function PresenceWheel({ model, state, failFile = "presence.json", building, onBuilding, onOpen, width = 1100, rowDetails }: {
  rowDetails?: Map<string, string>; model: WheelModel | null; state: WheelState; failFile?: string; building: boolean; onBuilding: (b: boolean) => void; onOpen?: (s: string) => void; width?: number;
}) {
  const [ref, W0] = useStageWidth<HTMLDivElement>(width);
  const narrow = W0 < 850;
  const CW = narrow ? Math.max(0, W0 - 2) : Math.max(480, W0 - SIDE - 2);
  /* the wheel is never drawn larger than 1.05x its frame; a wider column centres it */
  const uid = useId().replace(/:/g, "");
  const [focusInd, setFocusInd] = useState<string | null>(null);
  const [hoverS, setHoverS] = useState<string | null>(null);

  const cy = FH / 2 + 4, r0 = 132, lmax = 118, rim = r0 + lmax + 74;
  /* edge labels sit just outside the rim, so the scale is set so the widest label still fits inside the column */
  const labelOff = rim + 36;
  const lscale = useMemo(() => scaleLinear().domain([0.24, 0.92]).range([14, lmax]).clamp(true), []);
  const inLen = (p: WheelItem) => scaleLinear().domain([0.3, 0.5]).range([16, 50]).clamp(true)(p.score);
  const tierCol = (p: WheelItem) => (p.avoid ? "var(--cv-paper)" : p.tier === "IGNITED" ? "var(--cv-rust)" : p.tier === "PRESENT" ? "var(--cv-ink)" : "var(--cv-grey)");
  const items = useMemo(() => (model?.items ?? []), [model]);

  const sectors = useMemo<Sector[]>(() => {
    const by = new Map<string, WheelItem[]>();
    for (const p of items) by.set(p.ind, [...(by.get(p.ind) ?? []), p]);
    const out = [...by].map(([ind, arr]) => ({
      ind, arr: [...arr].sort((a, b) => Number(a.avoid) - Number(b.avoid) || b.score - a.score), strong: arr.filter((p) => isStrong(p.tier)).length, avoid: arr.filter((p) => p.avoid).length, a0: 0, a1: 0,
    }));
    return out.sort((a, b) => b.strong - a.strong || b.arr.length - a.arr.length || a.ind.localeCompare(b.ind));
  }, [items]);

  /* angular layout: each sector takes its share of the circle; the focused sector is widened so its names can be read */
  const laid = useMemo(() => {
    const GAP = 1.1;
    const wSlot = (s: Sector) => (focusInd && s.ind === focusInd ? 2.5 : 1);
    const total = sum(sectors, (s) => s.arr.length * wSlot(s) + GAP) || 1;
    const unit = (Math.PI * 2) / total;
    let a = 0;
    const pos = new Map<string, { a: number; slot: number }>();
    const secs = sectors.map((s) => {
      a += (GAP * unit) / 2;
      const a0 = a, slot = unit * wSlot(s);
      s.arr.forEach((p, i) => pos.set(p.s, { a: a + slot * (i + 0.5), slot }));
      a += s.arr.length * slot;
      const a1 = a;
      a += (GAP * unit) / 2;
      return { ...s, a0, a1 };
    });
    return { secs, pos };
  }, [sectors, focusInd]);

  const labelled = new Set([...items].sort((a, b) => (b.exc ?? 0) - (a.exc ?? 0) || b.score - a.score || a.s.localeCompare(b.s)).slice(0, 8).map(p => p.s));
  const labelFont = narrow ? 12 : 13;
  const labelW = Math.max(4, ...[...labelled].map((s) => s.length)) * labelFont * 0.62 + 6;
  const sc = Math.max(0.2, Math.min(0.48, (CW / 2 - labelW) / labelOff));
  const CH = FH * sc, FWe = CW / sc, cx = FWe / 2;
  const deg = (a: number) => (a * 180) / Math.PI - 90;
  const flip = (a: number) => { const d = ((deg(a) % 360) + 360) % 360; return d > 90 && d < 270; };
  const pt = (a: number, r: number): [number, number] => [cx + r * Math.sin(a), cy - r * Math.cos(a)];
  const tipOf = (p: WheelItem, a: number): [number, number] => (p.avoid ? pt(a, r0 - inLen(p)) : pt(a, r0 + lscale(p.score)));
  /* labels: one column left, one right, evenly spaced by tip height so no two label boxes can touch */
  const labelPos = new Map<string, { x: number; y: number; right: boolean }>();
  for (const right of [false, true]) {
    const names = items.filter(p => labelled.has(p.s) && (Math.sin(laid.pos.get(p.s)?.a ?? 0) >= 0) === right)
      .sort((a, b) => tipOf(a, laid.pos.get(a.s)?.a ?? 0)[1] - tipOf(b, laid.pos.get(b.s)?.a ?? 0)[1]);
    const step = (labelFont / sc) * 1.7;
    names.forEach((p, i) => labelPos.set(p.s, { x: right ? cx + labelOff : cx - labelOff, y: cy + (i - (names.length - 1) / 2) * step, right }));
  }
  const hover = hoverS ? items.find((p) => p.s === hoverS) ?? null : null;
  const hoverA = hover ? laid.pos.get(hover.s)?.a ?? 0 : 0;

  const focusSector = (ind: string) => { setFocusInd(ind); };
  const clearFocus = () => { setFocusInd(null); setHoverS(null); };
  const strongCount = items.filter((p) => p.strong).length;
  const center = model ? { ig: model.ignited, pr: model.present, av: model.selling } : { ig: 0, pr: 0, av: 0 };
  const clusters = sectors.filter((s) => s.strong >= 2).slice(0, 9);
  const avoidRows = (model?.all ?? []).filter((p) => p.avoid);

  if (state === "error") return <div className="cv-root" data-el="C-PH-WHEEL"><CalmState code="E1" step="unusual-buying step" file={failFile} /></div>;
  if (state === "loading" || !model) return <div className="cv-root" data-el="C-PH-WHEEL" aria-busy="true"><CalmState code="E0" file="presence.json" /></div>;

  return (
    <section className="cv-root cv-wheel" aria-label="Unusual buying" data-el="C-PH-WHEEL-VIEW" ref={ref}>
      <div className="cv-stage">
        <div className="cv-ctrl">
          <span>Show</span>
          <button type="button" className="cv-btn" aria-pressed={building} onClick={() => { setFocusInd(null); setHoverS(null); onBuilding(!building); }}>+ building (weaker)</button>
          <span className="cv-sp" />
          <span className="cv-legend"><span><i style={{ background: "var(--cv-rust)" }} />{plain("IGNITED").body}</span><span><i style={{ background: "var(--cv-ink)" }} />{plain("PRESENT").body}</span><span><i style={{ background: "var(--cv-grey)" }} />{plain("BUILDING").body}</span><span><i style={{ background: "var(--cv-paper)", borderColor: "var(--cv-rust)" }} />{plain("SELLING").body}</span></span>
        </div>
        <div style={{ display: "flex", flexDirection: narrow ? "column" : "row", position: "relative" }}>
          <div className="cv-canvas" style={{ width: CW, height: CH, flex: "0 0 auto" }}>
            <svg width={CW} height={CH} viewBox={`0 0 ${FWe} ${FH}`} role="img" aria-label="Unusual names as spokes, grouped by industry" onMouseLeave={clearFocus} style={{ display: "block" }}>
              <circle cx={cx} cy={cy} r={r0} fill="none" stroke="var(--cv-ink)" strokeWidth={1.2} />
              <circle cx={cx} cy={cy} r={r0 + lmax * 0.5} fill="none" stroke="var(--cv-hair)" strokeDasharray="2 4" />
              <circle cx={cx} cy={cy} r={r0 + lmax} fill="none" stroke="var(--cv-hair)" strokeDasharray="2 4" />
              {laid.secs.map((s, si) => {
                const mid = (s.a0 + s.a1) / 2, bottom = Math.cos(mid) < 0, rr = rim + 16;
                const band = arc()({ innerRadius: rim - 4, outerRadius: rim + (s.strong >= 2 ? 5 : 1), startAngle: s.a0, endAngle: s.a1 }) ?? "";
                const a0 = s.a0 + 0.004, a1 = s.a1 - 0.004;
                const path = bottom ? `M${pt(a1, rr + 8)} A${rr + 8},${rr + 8} 0 0 0 ${pt(a0, rr + 8)}` : `M${pt(a0, rr)} A${rr},${rr} 0 0 1 ${pt(a1, rr)}`;
                const label = `${s.ind.length > 30 ? `${s.ind.slice(0, 29)}…` : s.ind} ×${s.strong || s.arr.length}`;
                const arcLen = (a1 - a0) * (bottom ? rr + 8 : rr);
                const showL = (s.strong >= 2 || focusInd === s.ind) && (arcLen > label.length * 5.9 + 8 || focusInd === s.ind);
                const dimmed = focusInd != null && s.ind !== focusInd;
                return (
                  <g key={s.ind} opacity={dimmed ? 0.25 : 1}><title>{s.ind}: {s.strong} unusual, {s.arr.length} shown, {s.avoid} selling</title>
                    <path data-cluster-count={s.strong} d={band} transform={`translate(${cx},${cy})`} fill={s.strong >= 2 ? "var(--cv-ink)" : "var(--cv-grey)"} />
                    <path id={`${uid}-sp${si}`} d={path} fill="none" />
                    {false && <text style={{ font: `${s.strong >= 2 ? 700 : 500} 10.5px var(--cv-mono)` }} opacity={dimmed ? 0.3 : 1}><textPath href={`#${uid}-sp${si}`} startOffset="50%" textAnchor="middle">{label}</textPath></text>}
                  </g>
                );
              })}
              {items.map((p) => {
                const pos = laid.pos.get(p.s);
                if (!pos) return null;
                const a = pos.a, tipX = p.avoid ? r0 - inLen(p) : r0 + lscale(p.score);
                const dimmed = focusInd != null && p.ind !== focusInd;
                const showName = false;
                const f = flip(a), end = r0 + lscale(p.score) + (p.tier === "IGNITED" ? 10 : 7);
                const sw = clamp(pos.slot * (r0 + 6) * 0.52, 2.6, 11);
                const isOn = hoverS === p.s;
                return (
                  <g key={p.s} transform={`translate(${cx},${cy}) rotate(${deg(a)})`} opacity={dimmed ? 0.13 : focusInd && hoverS && p.ind === focusInd && !isOn ? 0.55 : 1}
                    role="button" tabIndex={0} aria-label={`${p.s}: ${plain(p.avoid ? "SELLING" : p.tier).body}`} onFocus={() => { setHoverS(p.s); setFocusInd(p.ind); }} onBlur={clearFocus} onKeyDown={e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen?.(p.s); } }} style={{ cursor: "crosshair" }} onMouseEnter={() => { setHoverS(p.s); setFocusInd(p.ind); }} onMouseLeave={() => setHoverS((h) => (h === p.s ? null : h))}
                    onClick={() => onOpen?.(p.s)}>
                    <title>{`${p.s}: ${p.plain}. ${rowDetails?.get(p.s) ?? ""}`}</title><line x1={r0} y1={0} x2={tipX} y2={0} stroke={p.avoid ? "var(--cv-rust)" : tierCol(p)} strokeWidth={sw}
                      strokeDasharray={p.avoid ? "3 2" : undefined} strokeLinecap="butt" />
                    {p.tier === "IGNITED" && <circle cx={tipX} cy={0} r={sw * 0.5 + 2.5} fill="var(--cv-rust)" />}
                    {showName && (
                      <text className="cv-halo" fontSize={10} fontWeight={p.tier === "IGNITED" ? 700 : 500}
                        style={p.avoid ? { fill: "var(--cv-rust)" } : undefined}
                        x={p.avoid ? (f ? -(r0 + 8) : r0 + 8) : f ? -end : end} y={3.5} textAnchor={f ? "end" : "start"} transform={f ? "rotate(180)" : undefined}>{p.s}</text>
                    )}
                  </g>
                );
              })}
              {items.filter(p => labelled.has(p.s)).map(p => {
                const pos = labelPos.get(p.s)!, a = laid.pos.get(p.s)?.a ?? 0, tip = tipOf(p, a);
                return <g key={`label-${p.s}`} className="cm-wheel-label" onMouseEnter={() => { setHoverS(p.s); setFocusInd(p.ind); }} onMouseLeave={clearFocus}>
                  <line x1={tip[0]} y1={tip[1]} x2={pos.x + (pos.right ? -4 : 4)} y2={pos.y - 4} stroke="var(--cv-hair)" />
                  <text x={pos.x} y={pos.y} textAnchor={pos.right ? "start" : "end"} style={{ fontSize: labelFont / sc, fontFamily: "var(--cv-sans)", fontWeight: 600 }}>{p.s}<title>{p.plain}</title></text>
                </g>;
              })}
              <text x={cx} y={cy + 4} textAnchor="middle" style={{ font: "700 78px var(--cv-sans)", letterSpacing: "-0.05em" }}>{center.ig + center.pr}</text>
              {laid.secs.map((s) => (
                <path key={"w" + s.ind} d={arc()({ innerRadius: r0 - 62, outerRadius: r0 + lmax + 78, startAngle: s.a0 - 0.002, endAngle: s.a1 + 0.002 }) ?? ""} transform={`translate(${cx},${cy})`}
                  fill="transparent" style={{ cursor: "crosshair" }} onMouseEnter={() => focusSector(s.ind)}
                  onMouseMove={(ev) => {
                    const box = ev.currentTarget.ownerSVGElement!.getBoundingClientRect();
                    const mx = (ev.clientX - box.left) / sc, my = (ev.clientY - box.top) / sc;
                    const ang = (Math.atan2(mx - cx, -(my - cy)) + Math.PI * 2) % (Math.PI * 2);
                    let best: WheelItem | null = null, bd = 9;
                    for (const p of s.arr) { const a = laid.pos.get(p.s)?.a ?? 0; const dd = Math.abs(((a - ang + Math.PI * 3) % (Math.PI * 2)) - Math.PI); if (dd < bd) { bd = dd; best = p; } }
                    if (best && best.s !== hoverS) setHoverS(best.s);
                  }}><title>{`${s.ind}: ${s.strong} unusual, ${s.arr.length} shown, ${s.avoid} selling`}</title></path>
              ))}
            </svg>
            {hover && (() => {
              const [px, py] = tipOf(hover, hoverA);
              const call = hover.call;
              const dm = hover.dims ?? {};
              return (
                <div className="hover-card cm-wheel-hover" role="tooltip"><ConceptCard ax={px * sc} ay={py * sc} boxW={CW} boxH={CH} w={290} h={360} gap={46 * sc} testId={hover.s}>
                  <h4>{hover.s}<span className={"cv-tag" + (call === "AVOID" ? " rust" : " dark")}>{call}</span></h4>
                  <div className="cv-sub">{hover.ind} · {hover.tier} · rank {hover.rank ?? "missing"}</div>
                  <div className="cv-plain">{hover.plain || "missing: no plain reason in presence.json"}</div>
                  <dl className="cv-dl">
                    <dt>Day move / ADR</dt><dd>{sgn(hover.ret)}% / {fx(hover.adr)}%</dd>
                    <dt>Footprint</dt><dd>{hover.foot ?? "missing"}</dd>
                    <dt>Unusual measures</dt><dd>{hover.exc ?? "missing"}</dd>
                    <dt>Turnover</dt><dd>{hover.mdv == null ? "missing" : `${fx(hover.mdv)} Cr/day`}</dd>
                    <dt>Catalyst</dt><dd style={{ maxWidth: 150 }}>{hover.catalyst ?? "none"}</dd>
                  </dl>
                  <div className="cv-bar6" style={{ marginTop: 7, paddingTop: 4, borderTop: "1px solid var(--cv-hair)" }} aria-label="Six dimension scores">
                    {DIM.map((k) => <span key={k} title={DIM_WORD[k]}><i style={{ height: Math.round((dm[k] ?? 0) * 22) + 1 }} />{k}</span>)}
                  </div>
                  <div className="cv-note">{hover.maturity ?? "no decision row"}: <b>attention only</b>, the entry is not proven.
                    {hover.entry != null ? ` Next session: buy-stop ${fx(hover.entry, 2)}, stop ${fx(hover.stop, 2)}.` : " Next-session entry: missing."}
                    {hover.life ? ` Lifecycle: ${hover.life}.` : ""}
                  </div>
                  <p className="cm-full-evidence">{rowDetails?.get(hover.s)}</p>
                </ConceptCard></div>
              );
            })()}
          </div>
          <aside className="cv-list" style={narrow ? { width: "100%", maxHeight: 360 } : { width: SIDE, height: CH }} aria-label="Clusters and selling">
            <div style={{ margin: "0 0 12px", padding: "6px 8px", border: "1.5px solid var(--cv-ink)", font: "500 11px/1.45 var(--cv-mono)" }}>
              BUY (ACT only): <b style={{ fontSize: 15 }}>{model.ready}</b>
              <br /><span style={{ color: "var(--cv-mute)", fontWeight: 400 }}>{model.ready ? "" : "Every unusual name is watch only: buying this signal lost money when tested."}</span>
            </div>
            <h3>Clusters</h3>
            <div className="cv-sub">Rim band = industries with two or more unusual names. Hover to gather.</div>
            {clusters.map((s) => (
              <button type="button" key={s.ind} className={"cv-row" + (focusInd === s.ind ? " is-on" : "")} onMouseEnter={() => { focusSector(s.ind); const p = s.arr[0]; if (p) setHoverS(p.s); }} onMouseLeave={clearFocus}>
                <div className="cv-n">{s.ind} <span style={{ font: "500 11px var(--cv-mono)", color: "var(--cv-mute)" }}>×{s.arr.length}</span></div>
                <div className="cv-d">{s.arr.map((p) => <i key={p.s} className={p.tier === "IGNITED" ? "is-ig" : ""} />)}</div>
                <div className="cv-t">{s.arr.slice(0, 6).map((p) => p.s).join(" · ")}{s.arr.length > 6 ? " …" : ""}</div>
              </button>
            ))}
            {!clusters.length && <div className="cv-sub">No industry has two or more unusual names tonight.</div>}
            <h3 style={{ marginTop: 16 }}>Selling (avoid for now)</h3>
            <div className="cv-sub">Big holders are selling.</div>
            {avoidRows.map((p) => (
              <button type="button" key={p.s} className="cv-row" style={{ padding: "4px" }} onMouseEnter={() => { if (p.ind) { focusSector(p.ind); setHoverS(p.s); } }} onMouseLeave={clearFocus} onClick={() => onOpen?.(p.s)}>
                <div className="cv-n" style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>{p.s} <span style={{ font: "500 13px var(--cv-sans)", color: "var(--cv-mute)" }}>{sgn(p.ret)}% · {p.ind ? (p.ind.length > 22 ? `${p.ind.slice(0, 21)}…` : p.ind) : "no industry"}</span></div>
              </button>
            ))}
            {!avoidRows.length && <div className="cv-sub">No name shows unusual selling today.</div>}
          </aside>
        </div>
      </div>
      <p className="cv-miss"><HoverTerm term="Wheel coverage" detail={model.missing.join("; ") || "All source fields present."}>{model.session ? `Session ${dlabel(model.session)}` : "Session not read"} · {strongCount} unusual shown · {model.building} building{building ? " included" : " hidden; use the filter"}{model.noIndustry ? ` · ${model.noIndustry} names have no industry` : ""}</HoverTerm>
        <span className="cv-centre-words"> · {center.ig} moving · {center.pr} buyers · {center.av} selling inward</span></p>
    </section>
  );
}
