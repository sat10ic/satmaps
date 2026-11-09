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
import { AXIS_MAX, RULER_MAX, HEAT_N, FLOW_V2_STATE_TAG, dotKind, fx1, heatFill, swarm, tx, type GroupRow, type Stack } from "./flowV2";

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
const STRIP_W = 190, STRIP_H = 22, DOT_R = 2.4, LANES = 5;
const CELL = 5;
function GroupStrip({ g, onOpenSymbol }: { g: GroupRow; onOpenSymbol: (s: string) => void }) {
  const xs = g.arr.map((c) => tx(c.rmvTrue, STRIP_W - 6) + 3);
  const lanes = swarm(xs, DOT_R, LANES);
  const mid = STRIP_H / 2, step = 4;
  const order = g.arr.map((c, i) => ({ c, i, k: dotKind(c) })).sort((a, b) => (a.k === "edge" ? 1 : 0) - (b.k === "edge" ? 1 : 0));
  return (
    <svg className="f2-strip" viewBox={`0 0 ${STRIP_W} ${STRIP_H}`} width={STRIP_W} height={STRIP_H} role="img" aria-label={`${g.name}: ${g.n} names by tightness`}>
      <rect className="f2-zc" x={tx(DEFINITIONS.coiled, STRIP_W - 6) + 3} y={0} width={STRIP_W - 3 - (tx(DEFINITIONS.coiled, STRIP_W - 6) + 3)} height={STRIP_H} />
      <rect className="f2-zt" x={tx(DEFINITIONS.tight, STRIP_W - 6) + 3} y={0} width={STRIP_W - 3 - (tx(DEFINITIONS.tight, STRIP_W - 6) + 3)} height={STRIP_H} />
      <line className="f2-base" x1={0} x2={STRIP_W} y1={mid} y2={mid} />
      <line className="f2-zl" x1={tx(DEFINITIONS.coiled, STRIP_W - 6) + 3} x2={tx(DEFINITIONS.coiled, STRIP_W - 6) + 3} y1={0} y2={STRIP_H} />
      {order.map(({ c, i, k }) => (
        <circle key={c.s} data-sym={c.s} data-kind={k} className={`f2-dot is-${k}`} cx={xs[i]} cy={mid + lanes[i]! * step} r={k === "edge" ? DOT_R + 1.1 : DOT_R} onClick={() => onOpenSymbol(c.s)}>
          <title>{`${c.s} · tightness ${fx1(c.rmvTrue)} today (${c.tight ? COIL_WORD[c.tight] : "not read"}) · ${strengthWord(c.rs)}${c.prime ? " · in the tightest zone" : ""} · ${flowTierWord(c.tier).body}`}</title>
        </circle>
      ))}
    </svg>
  );
}
function Heat({ g }: { g: GroupRow }) {
  if (!g.up) return <span className="f2-heat is-none" title={g.small ? "Small groups: no shared 20-session series" : "No 20-session up-share series for this industry (today_slice groups.industry.up20)"} />;
  const cells = [...Array.from({ length: Math.max(0, HEAT_N - g.up.length) }, () => null as number | null), ...g.up];
  const dates = [...Array.from({ length: Math.max(0, HEAT_N - g.upDates.length) }, () => ""), ...g.upDates];
  return (
    <svg className="f2-heat" viewBox={`0 0 ${HEAT_N * CELL} 14`} width={HEAT_N * CELL} height={14} role="img" aria-label={`${g.name}: share of stocks up, last ${HEAT_N} sessions`}>
      {cells.map((v, i) => <rect key={i} data-cell="1" x={i * CELL + 0.5} y={0} width={CELL - 1} height={14} fill={heatFill(v)}><title>{`${dates[i] || "no session"}: ${v == null ? "not recorded" : `${v} of every 100 ${g.name} stocks rose`}`}</title></rect>)}
    </svg>
  );
}
function GroupLine({ g, rank, onOpenSymbol, onOpenInd }: { g: GroupRow; rank: number | null; onOpenSymbol: (s: string) => void; onOpenInd: (n: string) => void }) {
  const tops = [...g.arr].sort((a, b) => (a.rmvTrue ?? 99) - (b.rmvTrue ?? 99)).slice(0, 3).map((t) => `${t.s} ${fx1(t.rmvTrue)}`).join(", ");
  const hover = g.small
    ? `${g.name} (each under ${DEFINITIONS.minimumCount} names): n too small, not ranked. ${g.coiling} of ${g.n} names coiling today; ${g.edge} tight and strong. Every name is drawn.`
    : `${g.name}: ${g.coiling} of ${g.n} names coiling today (${Math.round(g.share * 100)} of every 100); ${g.tight} tight or ultra-tight; ${g.prime} in the tightest zone; ${g.edge} tight and strong. Median tightness score ${fx1(g.med)}; median strength ${g.medRs == null ? "–" : Math.round(g.medRs)} of 100. Tightest: ${tops}.`;
  return (
    <li className={`f2-g${g.small ? " is-small" : ""}`} data-ind={g.small ? undefined : g.name} data-rank={rank ?? undefined} data-share={g.small ? undefined : g.share.toFixed(3)} data-n={g.small ? undefined : g.n}
      data-small={g.small ? "true" : undefined} data-unranked={g.small ? "true" : undefined} title={hover}>
      {g.small
        ? <span className="f2-gname" data-chart-label>{g.name}<em> · n too small</em></span>
        : <button type="button" className="f2-gname" data-chart-label onClick={() => onOpenInd(g.name)}>{g.name}</button>}
      <span className="f2-share" data-chart-label>
        <i className={g.small ? "is-hatch" : ""}><b style={{ width: `${Math.round(g.share * 100)}%` }} /></i>
        <em>{g.coiling}/{g.n}</em>
      </span>
      <GroupStrip g={g} onOpenSymbol={onOpenSymbol} />
      <Heat g={g} />
    </li>
  );
}
export function GroupMultiples({ ranked, small, onOpenSymbol, onOpenInd, narrow }: { ranked: GroupRow[]; small: GroupRow | null; onOpenSymbol: (s: string) => void; onOpenInd: (n: string) => void; narrow: boolean }) {
  if (!ranked.length && !small) return <p className="t2-grey" data-el="F2-GROUPS">Flow list not built tonight.</p>;
  const half = narrow ? ranked.length : Math.ceil((ranked.length + (small ? 1 : 0)) / 2);
  const cols: GroupRow[][] = narrow ? [ranked] : [ranked.slice(0, half), ranked.slice(half)];
  /* both column headers carry only short axis words (no repeated sentence); the window sits in the key line */
  const head = (
    <div className="f2-g f2-ghead" aria-hidden="true" data-chart-label>
      <span>industry</span><span>coiling</span>
      <span className="f2-ax"><b>← looser</b><b>tighter →</b></span>
      <span>stocks up</span>
    </div>
  );
  return (
    <div className="f2-groups" data-el="F2-GROUPS">
      <p className="t2-list-h" data-rank-header>ranked by share coiling today · groups of {DEFINITIONS.minimumCount}+ names · {FLOW_V2_STATE_TAG}</p>
      <div className="f2-cols">
        {cols.map((c, ci) => (
          <div className="f2-col" key={ci}>
            {head}
            <ol className="f2-glist">
              {c.map((g, i) => <GroupLine key={g.name} g={g} rank={ci === 0 ? i + 1 : half + i + 1} onOpenSymbol={onOpenSymbol} onOpenInd={onOpenInd} />)}
              {small && ci === cols.length - 1 && <GroupLine g={small} rank={null} onOpenSymbol={onOpenSymbol} onOpenInd={onOpenInd} />}
            </ol>
          </div>
        ))}
      </div>
      <p className="t2-legend f2-key" data-chart-label><i className="f2-k is-edge" />tight and strong <i className="f2-k is-strong" />strong <i className="f2-k is-weak" />not strong <i className="f2-kz" />coiling zone (25 or less) <i className="f2-kz is-t" />tight (15 or less) <i className="f2-kh up" /><i className="f2-kh down" />more / fewer than half of the industry up, each of the last {HEAT_N} sessions</p>
    </div>
  );
}

/* ---------- block 2: which names are tight and strong (ranked rulers) ---------- */
const RW = 190, RH = 18;
function Ruler({ c }: { c: CoilRow }) {
  const x = (v: number) => tx(v, RW - 12, RULER_MAX) + 6;
  return (
    <svg className="f2-ruler" viewBox={`0 0 ${RW} ${RH}`} width={RW} height={RH} role="img" aria-label={`${c.s} tightness ${fx1(c.rmvTrue)}`}>
      <rect className="f2-zc" x={x(DEFINITIONS.coiled)} y={2} width={x(0) - x(DEFINITIONS.coiled)} height={RH - 4} />
      <rect className="f2-zt" x={x(DEFINITIONS.tight)} y={2} width={x(0) - x(DEFINITIONS.tight)} height={RH - 4} />
      <rect className="f2-zu" x={x(DEFINITIONS.ultra)} y={2} width={x(0) - x(DEFINITIONS.ultra)} height={RH - 4} />
      <line className="f2-base" x1={x(RULER_MAX)} x2={x(0)} y1={RH / 2} y2={RH / 2} />
      {c.prime && <circle className="f2-ring" cx={x(c.rmvTrue ?? RULER_MAX)} cy={RH / 2} r={6.6} />}
      <circle className="f2-dot is-edge" cx={x(c.rmvTrue ?? RULER_MAX)} cy={RH / 2} r={4.2} />
    </svg>
  );
}
function StrengthBar({ rs }: { rs: number | null }) {
  const W = 84, v = Math.max(0, Math.min(100, rs ?? 0));
  return (
    <svg className="f2-rs" viewBox={`0 0 ${W} ${RH}`} width={W} height={RH} role="img" aria-label={strengthWord(rs)}>
      <rect className="f2-rs-t" x={0} y={6} width={W} height={6} />
      <rect className="f2-rs-b" x={0} y={6} width={(v / 100) * W} height={6} />
      <line className="f2-rs-k" x1={(DEFINITIONS.strong / 100) * W} x2={(DEFINITIONS.strong / 100) * W} y1={2} y2={16} />
      <line className="f2-rs-k" x1={(DEFINITIONS.tightestStrength / 100) * W} x2={(DEFINITIONS.tightestStrength / 100) * W} y1={2} y2={16} />
    </svg>
  );
}
export function EdgeRulers({ m, onOpenSymbol }: { m: CoilModel; onOpenSymbol: (s: string) => void }) {
  const notStrong = m.counts.tight - m.counts.edges;
  return (
    <div className="f2-edges" data-el="F2-EDGES">
      <p className="t2-list-h" data-rank-header title={`Tight = tightness score ${DEFINITIONS.tight} or less today; strong = strength ${DEFINITIONS.strong}+ over 3 months. Ring = tightest zone (strength ${DEFINITIONS.tightestStrength}+): ${m.counts.prime} names.`}>ranked by tightness today · {FLOW_V2_STATE_TAG}</p>
      <div className="f2-e f2-ehead" aria-hidden="true" data-chart-label>
        <span>name</span>
        <span className="f2-rax">{[RULER_MAX, DEFINITIONS.coiled, DEFINITIONS.tight, DEFINITIONS.ultra, 0].map((v) => <b key={v} style={{ left: `${((tx(v, RW - 12, RULER_MAX) + 6) / RW) * 100}%` }}>{v}</b>)}</span>
        <span className="f2-tv">score</span>
        <span>strength</span>
      </div>
      {m.edges.length === 0 && <p className="t2-grey">No name is both tight and strong today.</p>}
      <ol className="f2-elist">
        {m.edges.map((c, i) => (
          <li key={c.s} className="f2-e" data-sym={c.s} data-rank={i + 1} data-rmv={c.rmvTrue ?? ""}
            title={`${c.s} · ${c.ind} · tightness ${fx1(c.rmvTrue)} today (${c.tight ? COIL_WORD[c.tight] : "not read"}) · ${strengthWord(c.rs)}${c.prime ? " · in the tightest zone" : ""} · volume ${fx1(c.rvol)}x its 20-day usual · distance to pivot ${c.toPivot == null ? "missing" : `${c.toPivot > 0 ? "+" : ""}${c.toPivot.toFixed(1)}%`} · ${flowTierWord(c.tier).body}`}>
            <button type="button" className="f2-sym" data-chart-label onClick={() => onOpenSymbol(c.s)}>{c.s}</button>
            <Ruler c={c} />
            <span className="f2-tv" data-chart-label>{fx1(c.rmvTrue)}</span>
            <span className="f2-rsw"><StrengthBar rs={c.rs} /><em data-chart-label>{c.rs == null ? "–" : Math.round(c.rs)}</em></span>
          </li>
        ))}
      </ol>
      <p className="t2-grey f2-notin">Not on this list: {notStrong} tight names that are not strong yet.</p>
    </div>
  );
}

/* ---------- drawer: read all values (one line per industry, every count) ---------- */
export function ValuesList({ ranked, smallNames, smallRows, breadth, missing }: { ranked: GroupRow[]; smallNames: string[]; smallRows: GroupRow[]; breadth: number | null; missing: string[] }) {
  const line = (g: GroupRow) => `${g.name}: ${g.n} names · ${g.coiling} coiling · ${g.tight} tight or ultra · ${g.prime} tightest zone · ${g.edge} tight and strong · median tightness ${fx1(g.med)} · median strength ${g.medRs == null ? "–" : Math.round(g.medRs)}`;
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
