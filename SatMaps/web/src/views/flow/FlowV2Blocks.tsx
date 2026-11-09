/* FLOW v2 face blocks (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_FLOW_2026-11.md.
   Band (two-tier mood + StateRibbon), hero stacked bar, block 1 ranked small multiples (dot strip + 20-session heat strip per industry),
   block 2 ranked rulers (every tight-and-strong name). Rules, not boxes; no black bars, no chips, no tables. No blue: FLOW has no ACT. */
import { useMemo, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type Mood } from "@/lib/deskData";
import { PHASE_WORDS, breadthSentence, strengthWord, flowTierWord, DEFINITIONS } from "@/lib/plain";
import { COIL_WORD } from "@/components/viz/vizCore";
import type { CoilModel, CoilRow } from "@/lib/conceptCoil";
import { HEAT_N, FLOW_V2_STATE_TAG, specialFlag, dotKind, fx1, heatFill, swarm, tx, type GroupRow, type Stack } from "./flowV2";

export type Strip = { state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null }; tonight_mood?: { mood?: string } | null };
export interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }

/* "bounce" is on the checker's jargon list; the large-cap phase BOUNCE reads "rebounding" (same as MAP v2) */
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" };

export function Block({ n, q, el, children, className }: { n: number; q: string; el: string; children: ReactNode; className?: string }) {
  return (
    <section className={`t2-block f2-block${className ? ` ${className}` : ""}`} data-el={el} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2></header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market ---------- */
export function Band({ ds, cal, ms, small, ready, breadth }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean; breadth: number | null }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="F2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="F2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="F2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="F2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${breadthSentence(breadth)} (setups.json regime.breadthPct).`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="F2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`} /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- hero: how much of the list is coiling (stacked bar, tighter to the right) ---------- */
export function StackBar({ s, missing }: { s: Stack; missing: string[] }) {
  const t = Math.max(1, s.total);
  const segs: { k: string; n: number; word: string; hover: string }[] = [
    { k: "loose", n: s.loose, word: "loose", hover: `tightness score above ${DEFINITIONS.coiled}: not coiling` },
    { k: "near", n: s.near, word: "near", hover: `tightness score ${DEFINITIONS.tight + 0.1}–${DEFINITIONS.coiled}: coiling, not yet tight` },
    { k: "tight", n: s.tight, word: "tight", hover: `tightness score ${DEFINITIONS.ultra + 0.1}–${DEFINITIONS.tight}` },
    { k: "ultra", n: s.ultra, word: "ultra", hover: `tightness score ${DEFINITIONS.ultra} or less` },
  ];
  const hover = `${s.total} names on the flow list (setups.json flowCohort), today. Coiling (near or tighter) ${s.coiling}; tight or ultra-tight ${s.tightAll}; tight and strong (strength ${DEFINITIONS.strong}+) ${s.edges}; tightest zone (tight and strength ${DEFINITIONS.tightestStrength}+) ${s.prime}.${s.none ? ` No tightness score: ${s.none}.` : ""} Missing: ${missing.join("; ")}.`;
  return (
    <div className="f2-stack" data-el="F2-STACK" data-total={s.total} title={hover}>
      <div className="f2-edgebar" data-chart-label>
        <span className="f2-edgew">{s.edges} tight and strong</span>
        <i data-el="F2-STACK-EDGE" data-n={s.edges} style={{ width: `${(100 * s.edges) / t}%` }} />
      </div>
      <div className="f2-sbar" role="img" aria-label={`List of ${s.total}: ${s.loose} loose, ${s.near} near, ${s.tight} tight, ${s.ultra} ultra tight`}>
        {segs.map((g) => <span key={g.k} className={`f2-seg is-${g.k}`} data-seg={g.k} data-n={g.n} style={{ width: `${(100 * g.n) / t}%` }} title={`${g.word} ${g.n} of ${s.total}: ${g.hover}`} />)}
      </div>
      <div className="f2-slab" data-chart-label aria-hidden="true">
        {segs.map((g, i) => <span key={g.k} className={`f2-sl is-${g.k}${i === segs.length - 1 ? " is-end" : ""}`} style={{ width: `${(100 * g.n) / t}%` }}><b>{g.word}</b> {g.n}</span>)}
      </div>
      <div className="f2-axisw" data-chart-label aria-hidden="true"><span>← wider</span><span>{s.total} names · tightness today</span><span>tighter →</span></div>
    </div>
  );
}

/* ---------- block 1: which groups are coiling together (ranked small multiples) ---------- */
/* Round 7 (orchestrator, 9 Nov): emphasis. Groups holding a tight-and-strong name lead at full strength with readable names and an aligned
   20-session heat matrix; the other groups follow below a clear break, quieter and smaller, every one still drawn. Same ranking rule inside both. */
type StripSize = { w: number; h: number; r: number; lanes: number; step: number };
const LEAD: StripSize = { w: 420, h: 26, r: 3.1, lanes: 5, step: 4.6 };
const QUIET: StripSize = { w: 150, h: 14, r: 1.7, lanes: 3, step: 3.4 };
function GroupStrip({ g, z, onOpenSymbol }: { g: GroupRow; z: StripSize; onOpenSymbol: (s: string) => void }) {
  const X = (v: number | null | undefined) => tx(v, z.w - 6) + 3;
  const xs = g.arr.map((c) => X(c.rmvTrue));
  const lanes = swarm(xs, z.r, z.lanes);
  const mid = z.h / 2;
  const order = g.arr.map((c, i) => ({ c, i, k: dotKind(c) })).sort((a, b) => (a.k === "edge" ? 1 : 0) - (b.k === "edge" ? 1 : 0));
  return (
    <svg className="f2-strip" viewBox={`0 0 ${z.w} ${z.h}`} width={z.w} height={z.h} role="img" aria-label={`${g.name}: ${g.n} names by tightness`}>
      <rect className="f2-zc" x={X(DEFINITIONS.coiled)} y={0} width={z.w - 3 - X(DEFINITIONS.coiled)} height={z.h} />
      <rect className="f2-zt" x={X(DEFINITIONS.tight)} y={0} width={z.w - 3 - X(DEFINITIONS.tight)} height={z.h} />
      <line className="f2-base" x1={0} x2={z.w} y1={mid} y2={mid} />
      <line className="f2-zl" x1={X(DEFINITIONS.coiled)} x2={X(DEFINITIONS.coiled)} y1={0} y2={z.h} />
      {order.map(({ c, i, k }) => (
        <circle key={c.s} data-sym={c.s} data-kind={k} className={`f2-dot is-${k}`} cx={xs[i]} cy={mid + lanes[i]! * z.step} r={k === "edge" ? z.r + 1.2 : z.r} onClick={() => onOpenSymbol(c.s)}>
          <title>{`${c.s} · tightness ${fx1(c.rmvTrue)} today (${c.tight ? COIL_WORD[c.tight] : "not read"}) · ${strengthWord(c.rs)}${c.prime ? " · in the tightest zone" : ""} · ${flowTierWord(c.tier).body}`}</title>
        </circle>
      ))}
    </svg>
  );
}
const HC = 11, HH = 20;
const upLine = (g: GroupRow) => (g.up ? `Share of the industry's stocks up, last ${g.up.length} sessions: ${g.up.map((v) => (v == null ? "–" : v)).join(" ")}.` : "No 20-session up-share series.");
function Heat({ g }: { g: GroupRow }) {
  if (!g.up) return <span className="f2-heat is-none" title="No 20-session up-share series for this industry (today_slice groups.industry.up20)" />;
  const cells = [...Array.from({ length: Math.max(0, HEAT_N - g.up.length) }, () => null as number | null), ...g.up];
  const dates = [...Array.from({ length: Math.max(0, HEAT_N - g.upDates.length) }, () => ""), ...g.upDates];
  return (
    <svg className="f2-heat" viewBox={`0 0 ${HEAT_N * HC} ${HH}`} width={HEAT_N * HC} height={HH} role="img" aria-label={`${g.name}: share of stocks up, last ${HEAT_N} sessions`}>
      {cells.map((v, i) => <rect key={i} data-cell="1" x={i * HC + 0.5} y={0} width={HC - 1} height={HH} fill={heatFill(v)}><title>{`${g.name} ${dates[i] || "no session"}: ${v == null ? "not recorded" : `${v} of every 100 stocks rose`}`}</title></rect>)}
    </svg>
  );
}
function hoverOf(g: GroupRow): string {
  const tops = [...g.arr].sort((a, b) => (a.rmvTrue ?? 99) - (b.rmvTrue ?? 99)).slice(0, 3).map((t) => `${t.s} ${fx1(t.rmvTrue)}`).join(", ");
  return g.small
    ? `${g.name} (each under ${DEFINITIONS.minimumCount} names): n too small, not ranked. ${g.coiling} of ${g.n} names coiling today; ${g.edge} tight and strong. Every name is drawn.`
    : `${g.name}: ${g.coiling} of ${g.n} names coiling today (${Math.round(g.share * 100)} of every 100); ${g.tight} tight or ultra-tight; ${g.prime} in the tightest zone; ${g.edge} tight and strong. Median tightness score ${fx1(g.med)}; median strength ${g.medRs == null ? "–" : Math.round(g.medRs)} of 100. Tightest: ${tops}. ${upLine(g)}`;
}
function GroupLine({ g, rank, lead, onOpenSymbol, onOpenInd }: { g: GroupRow; rank: number | null; lead: boolean; onOpenSymbol: (s: string) => void; onOpenInd: (n: string) => void }) {
  return (
    <li className={`f2-g ${lead ? "is-lead" : "is-quiet"}${g.small ? " is-small" : ""}`} data-ind={g.small ? undefined : g.name} data-lead={lead ? "true" : undefined} data-rank={rank ?? undefined}
      data-share={g.small ? undefined : g.share.toFixed(3)} data-n={g.small ? undefined : g.n} data-small={g.small ? "true" : undefined} data-unranked={g.small ? "true" : undefined} title={hoverOf(g)}>
      {g.small
        ? <span className="f2-gname" data-chart-label>{g.name}<em> · n too small</em></span>
        : <button type="button" className="f2-gname" data-chart-label title={g.name} onClick={() => onOpenInd(g.name)}>{g.name}{lead && <em className="f2-ecount"> · {g.edge} tight and strong</em>}</button>}
      <span className="f2-share" data-chart-label>
        <i className={g.small ? "is-hatch" : ""}><b style={{ width: `${Math.round(g.share * 100)}%` }} /></i>
        <em>{g.coiling}/{g.n}</em>
      </span>
      <GroupStrip g={g} z={lead ? LEAD : QUIET} onOpenSymbol={onOpenSymbol} />
      {lead && <Heat g={g} />}
    </li>
  );
}
/* how many of the lead groups rose (more than half their stocks up) each session: the co-movement read in one bar row */
function Together({ lead }: { lead: GroupRow[] }) {
  const withUp = lead.filter((g) => g.up && g.up.length);
  if (!withUp.length) return null;
  const dates = withUp[0]!.upDates;
  const cols = dates.map((d, i) => { const vals = withUp.map((g) => g.up![g.up!.length - dates.length + i] ?? null); return { d, up: vals.filter((v) => v != null && v > 50).length, down: vals.filter((v) => v != null && v < 50).length, n: vals.filter((v) => v != null).length }; });
  const n = withUp.length, H = 26;
  return (
    <li className="f2-g is-lead f2-together" aria-label="How many of these groups rose each session" data-el="F2-TOGETHER">
      <span className="f2-gname is-cap" data-chart-label>all {n} groups together</span>
      <span />
      <span className="f2-tcap" data-chart-label>bars: how many of the {n} rose (up) or fell (down) that session →</span>
      <svg className="f2-heat" viewBox={`0 0 ${dates.length * HC} ${H}`} width={dates.length * HC} height={H} role="img" aria-label="Groups rising and falling together, each session">
        <line x1={0} x2={dates.length * HC} y1={H / 2} y2={H / 2} className="f2-base" />
        {cols.map((c, i) => <g key={c.d}><rect className="f2-tu" x={i * HC + 1} y={H / 2 - (c.up / n) * (H / 2)} width={HC - 2} height={(c.up / n) * (H / 2)} /><rect className="f2-td" x={i * HC + 1} y={H / 2} width={HC - 2} height={(c.down / n) * (H / 2)} /><title>{`${c.d}: ${c.up} of ${c.n} groups had more than half their stocks up; ${c.down} had fewer than half`}</title></g>)}
      </svg>
    </li>
  );
}
export function GroupMultiples({ ranked, small, onOpenSymbol, onOpenInd, narrow }: { ranked: GroupRow[]; small: GroupRow | null; onOpenSymbol: (s: string) => void; onOpenInd: (n: string) => void; narrow: boolean }) {
  if (!ranked.length && !small) return <p className="t2-grey" data-el="F2-GROUPS">Flow list not built tonight.</p>;
  const rankOf = new Map(ranked.map((g, i) => [g.name, i + 1]));
  const lead = ranked.filter((g) => g.edge > 0), rest = ranked.filter((g) => g.edge === 0);
  const quiet: GroupRow[] = small ? [...rest, small] : rest;
  const ncol = narrow ? 1 : 3, per = Math.ceil(quiet.length / ncol);
  const qcols = Array.from({ length: ncol }, (_, i) => quiet.slice(i * per, (i + 1) * per));
  const d0 = lead.find((g) => g.upDates.length)?.upDates ?? [];
  return (
    <div className="f2-groups" data-el="F2-GROUPS">
      <p className="t2-list-h" data-rank-header>ranked by share coiling today, groups holding a tight-and-strong name first · groups of {DEFINITIONS.minimumCount}+ names · {FLOW_V2_STATE_TAG}</p>
      <div className="f2-lead" data-el="F2-LEAD">
        <div className="f2-g is-lead f2-ghead" aria-hidden="true" data-chart-label>
          <span>where the {lead.reduce((s, g) => s + g.edge, 0)} tight and strong names are</span><span>coiling</span>
          <span className="f2-ax"><b>← looser</b><b>tightness today</b><b>tighter →</b></span>
          <span className="f2-hx"><b>{d0[0]?.slice(5) ?? ""}</b><b>stocks up each session: green = most rose</b><b>{d0[d0.length - 1]?.slice(5) ?? ""}</b></span>
        </div>
        <ol className="f2-glist">
          {lead.map((g) => <GroupLine key={g.name} g={g} lead rank={rankOf.get(g.name) ?? null} onOpenSymbol={onOpenSymbol} onOpenInd={onOpenInd} />)}
          <Together lead={lead} />
        </ol>
      </div>
      <p className="f2-qh" data-chart-label>other groups, no tight-and-strong name · same ranking</p>
      <div className="f2-quiet" data-el="F2-QUIET">
        {qcols.map((c, ci) => (
          <ol className="f2-glist" key={ci}>
            {c.map((g) => <GroupLine key={g.name} g={g} lead={false} rank={g.small ? null : rankOf.get(g.name) ?? null} onOpenSymbol={onOpenSymbol} onOpenInd={onOpenInd} />)}
          </ol>
        ))}
      </div>
      <p className="t2-legend f2-key" data-chart-label><i className="f2-k is-edge" />tight and strong <i className="f2-k is-strong" />strong <i className="f2-k is-weak" />not strong <i className="f2-kz" />coiling zone (25 or less) <i className="f2-kz is-t" />tight (15 or less)</p>
    </div>
  );
}

/* ---------- block 2: which names are tight and strong (zoomed tightness × strength, every name labelled) ---------- */
const XT: [number, number] = [16, 6], YS: [number, number] = [74, 100];
type Lab = { s: string; x: number; y: number; lx: number; ly: number; w: number; lead: boolean };
/* deterministic label placement: each label tries rings of positions around its dot (nearest first); a label moved off its dot gets a leader line */
function placeAll(pts: { s: string; x: number; y: number }[], W: number, H: number, box: { l: number; r: number; t: number; b: number }): Lab[] {
  const taken: { x1: number; y1: number; x2: number; y2: number }[] = [];
  const out: Lab[] = [];
  const hit = (a: { x1: number; y1: number; x2: number; y2: number }) => taken.some((b) => !(a.x2 < b.x1 || a.x1 > b.x2 || a.y2 < b.y1 || a.y1 > b.y2)) || pts.some((p) => p.x > a.x1 - 4 && p.x < a.x2 + 4 && p.y > a.y1 - 4 && p.y < a.y2 + 4);
  const dirs: [number, number][] = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]];
  for (const p of [...pts].sort((a, b) => a.x - b.x || a.y - b.y).reverse()) {
    const w = p.s.length * 7.3 + 2, h = 12;
    let best: Lab | null = null;
    for (const rr of [8, 18, 30, 44, 60, 78, 98]) {
      for (const [dx, dy] of dirs) {
        const cx = p.x + dx * rr, cy = p.y + dy * rr * 0.7;
        const x1 = dx > 0 ? cx : dx < 0 ? cx - w : cx - w / 2, y1 = cy - h / 2;
        const a = { x1, y1, x2: x1 + w, y2: y1 + h };
        if (x1 < box.l + 2 || a.x2 > W - 2 || y1 < 2 || a.y2 > box.b - 2) continue;
        if (hit(a)) continue;
        best = { s: p.s, x: p.x, y: p.y, lx: x1, ly: y1, w, lead: rr > 8 }; break;
      }
      if (best) break;
    }
    if (!best) { const x1 = Math.min(W - w - 2, p.x + 8); best = { s: p.s, x: p.x, y: p.y, lx: x1, ly: p.y - 6, w, lead: false }; }
    taken.push({ x1: best.lx, y1: best.ly, x2: best.lx + best.w, y2: best.ly + h });
    out.push(best);
  }
  return out;
}
function EdgePlot({ m, W, onOpenSymbol, flag }: { m: CoilModel; W: number; onOpenSymbol: (s: string) => void; flag: string }) {
  const H = 330, box = { l: 34, r: W - 8, t: 8, b: H - 32 };
  const x = (v: number) => box.l + ((XT[0] - Math.max(XT[1], Math.min(XT[0], v))) / (XT[0] - XT[1])) * (box.r - box.l);
  const y = (v: number) => box.b - ((Math.max(YS[0], Math.min(YS[1], v)) - YS[0]) / (YS[1] - YS[0])) * (box.b - box.t);
  const pts = m.edges.map((c) => ({ s: c.s, x: x(c.rmvTrue ?? XT[0]), y: y(c.rs ?? YS[0]), c }));
  const labs = useMemo(() => placeAll(pts, W, H, box), [m, W]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <svg className="f2-eplot" viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label="Tight and strong names: tightness today against strength over 3 months">
      <rect className="f2-pz" x={box.l} y={box.t} width={box.r - box.l} height={y(DEFINITIONS.tightestStrength) - box.t} />
      <rect className="f2-pz" x={x(DEFINITIONS.ultra)} y={box.t} width={box.r - x(DEFINITIONS.ultra)} height={box.b - box.t} />
      <rect className="f2-pc" x={x(DEFINITIONS.ultra)} y={box.t} width={box.r - x(DEFINITIONS.ultra)} height={y(DEFINITIONS.tightestStrength) - box.t} />
      <line className="f2-zl" x1={box.l} x2={box.r} y1={y(DEFINITIONS.tightestStrength)} y2={y(DEFINITIONS.tightestStrength)} />
      <line className="f2-zl" x1={x(DEFINITIONS.ultra)} x2={x(DEFINITIONS.ultra)} y1={box.t} y2={box.b} />
      <rect className="f2-pframe" x={box.l} y={box.t} width={box.r - box.l} height={box.b - box.t} />
      <text className="f2-pt is-c" x={box.r - 4} y={box.b - 4} textAnchor="end">ultra tight (10 or less) →</text>
      <text className="f2-pt is-c" x={box.l + 4} y={y(DEFINITIONS.tightestStrength) - 4}>tightest zone: strength 85+</text>
      {[16, 14, 12, 10, 8, 6].map((v) => <text key={"x" + v} className="f2-pt" x={x(v)} y={box.b + 14} textAnchor="middle">{v}</text>)}
      {[75, 85, 95, 100].map((v) => <text key={"y" + v} className="f2-pt" x={box.l - 4} y={y(v) + 4} textAnchor="end">{v}</text>)}
      <text className="f2-pt" x={box.l} y={H - 2}>← looser · tightness today (zoomed: 6 to 16) · tighter →</text>
      <text className="f2-pt" x={box.l + 4} y={box.t + 12}>↑ stronger (strength over 3 months, zoomed: 74 to 100)</text>
      {labs.map((l) => l.lead && <line key={"l" + l.s} className="f2-lead-l" x1={l.x} y1={l.y} x2={l.lx < l.x ? l.lx + l.w : l.lx} y2={l.ly + 6} />)}
      {pts.map((p) => (
        <g key={p.s} data-sym={p.s} className="f2-ep" onClick={() => onOpenSymbol(p.s)}>
          {p.c.prime && <circle className="f2-ring" cx={p.x} cy={p.y} r={7.4} />}
          <circle className="f2-dot is-edge" cx={p.x} cy={p.y} r={4.6} />
          <title>{edgeHover(p.c, flag)}</title>
        </g>
      ))}
      {labs.map((l) => <text key={"t" + l.s} className="f2-plab" x={l.lx} y={l.ly + 10} onClick={() => onOpenSymbol(l.s)}>{l.s}</text>)}
    </svg>
  );
}
const edgeHover = (c: CoilRow, flag: string) => `${c.s} · ${c.ind} · tightness ${fx1(c.rmvTrue)} today (${c.tight ? COIL_WORD[c.tight] : "not read"}) · ${strengthWord(c.rs)}${c.prime ? " · in the tightest zone" : ""} · volume ${fx1(c.rvol)}x its 20-day usual${flag ? ` (${flag})` : ""} · distance to pivot ${c.toPivot == null ? "missing" : `${c.toPivot > 0 ? "+" : ""}${c.toPivot.toFixed(1)}%`} · ${flowTierWord(c.tier).body}`;
export function EdgeRulers({ m, onOpenSymbol, narrow }: { m: CoilModel; onOpenSymbol: (s: string) => void; narrow: boolean }) {
  const notStrong = m.counts.tight - m.counts.edges;
  const flag = specialFlag(m.asOf);
  return (
    <div className="f2-edges" data-el="F2-EDGES">
      <p className="t2-list-h" data-rank-header title={`Tight = tightness score ${DEFINITIONS.tight} or less today; strong = strength ${DEFINITIONS.strong}+ over 3 months. Ring = tightest zone (strength ${DEFINITIONS.tightestStrength}+): ${m.counts.prime} names.`}>ranked by tightness today · {FLOW_V2_STATE_TAG}</p>
      {m.edges.length === 0 ? <p className="t2-grey">No name is both tight and strong today.</p> : <EdgePlot m={m} W={narrow ? 358 : 470} onOpenSymbol={onOpenSymbol} flag={flag} />}
      <ol className="f2-elist">
        {m.edges.map((c, i) => (
          <li key={c.s} className="f2-e" data-sym={c.s} data-rank={i + 1} data-rmv={c.rmvTrue ?? ""} title={edgeHover(c, flag)}>
            <em data-chart-label>{i + 1}</em>
            <button type="button" className="f2-sym" data-chart-label onClick={() => onOpenSymbol(c.s)}>{c.s}</button>
            <span className="f2-tv" data-chart-label>{fx1(c.rmvTrue)} · {c.rs == null ? "–" : Math.round(c.rs)}</span>
          </li>
        ))}
      </ol>
      <p className="t2-grey f2-notin">Not on this list: {notStrong} tight names that are not strong yet.</p>
    </div>
  );
}
/* ---------- drawer: read all values (one line per industry, every count) ---------- */
export function ValuesList({ ranked, smallNames, smallRows, breadth, missing }: { ranked: GroupRow[]; smallNames: string[]; smallRows: GroupRow[]; breadth: number | null; missing: string[] }) {
  const line = (g: GroupRow) => `${g.name}: ${g.n} names · ${g.coiling} coiling · ${g.tight} tight or ultra · ${g.prime} tightest zone · ${g.edge} tight and strong · median tightness ${fx1(g.med)} · median strength ${g.medRs == null ? "–" : Math.round(g.medRs)}${g.up ? ` · stocks up, last ${g.up.length} sessions: ${g.up.map((v) => (v == null ? "–" : v)).join(" ")}` : ""}`;
  return (
    <div className="f2-values" data-el="F2-D-VALUES">
      <p>{breadthSentence(breadth)}.</p>
      <ol>{ranked.map((g) => <li key={g.name}>{line(g)}</li>)}</ol>
      <p>Groups under {DEFINITIONS.minimumCount} names (not ranked): {smallNames.length ? "" : "none"}</p>
      <ul>{smallRows.map((g) => <li key={g.name}>{line(g)}</li>)}</ul>
      <p>Missing: {missing.join("; ")}.</p>
    </div>
  );
}
export { specialFlag };
