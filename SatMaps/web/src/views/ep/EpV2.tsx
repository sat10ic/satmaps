/* EP v2 face (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_EP_2026-11.md.
   One question: of the stocks that jumped on news lately, which still hold the jump, and which can I still buy?
   Band (two-tier mood + StateRibbon) then five blocks; drawers hold the full study, every count and Learn.
   No black bars, no stamps, no chip rows, no tables on the face. No blue: EP has no ACT element (blue law, theme/act.css). */
import { useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type React from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type Mood } from "@/lib/deskData";
import { PHASE_WORDS } from "@/lib/plain";
import { brokeShare, buyRows, day2, day2History, EP_V2_EXPLAIN, epVerdict, HORIZON_TICK, HORIZON_WORD, monYear, MOOD_ROUTER, multiples, N_MIN, SERIES_ORDER, sgn, STATE_PLAIN, waffleGroups, yMax, type EpLane, type HoldState, type Ladder, type Panel, type StudyRow } from "./epV2Data";
import type { EpEvent } from "./EpScreen";

export type Strip = { state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null }; tonight_mood?: { mood?: string } | null; lanes?: EpLane[] | null };
export interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }

const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" };
export const dm = (d: string) => `${Number(d.slice(8))} ${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][Number(d.slice(5, 7)) - 1]}`;
export const TYPE_PLAIN: Record<string, string> = { EP: "on news", Thrust: "without news", Unknown: "news not checked" };
export const ST_HOVER: Record<HoldState, string> = { Holding: "Holding: above the 70% line of the jump day and above the 20-day average.", "Pulled back": "Pulled back: under the 70% line or the 20-day average, still above the jump-day low.", Broken: "Gave it back: closed under the jump-day low." };

/* one glyph per hold state, used by the waffle, the buy bars, the list and the next-day strip */
export function Glyph({ state, ring, x, y, r = 5 }: { state: HoldState; ring?: boolean; x: number; y: number; r?: number }) {
  return (
    <g className="e2-glyph" data-state={state}>
      {ring && <circle cx={x} cy={y} r={r + 3.2} className="e2-ring" />}
      {state === "Holding" ? <circle cx={x} cy={y} r={r} className="e2-g-hold" /> : state === "Pulled back" ? <circle cx={x} cy={y} r={r - 0.8} className="e2-g-pb" /> : <path d={`M${x - r + 1},${y - r + 1} L${x + r - 1},${y + r - 1} M${x + r - 1},${y - r + 1} L${x - r + 1},${y + r - 1}`} className="e2-g-brk" />}
    </g>
  );
}

/* legend keys as HTML (wraps at 390, never scales down) */
function Key({ items }: { items: [ReactNode, string][] }) {
  return <div className="e2-keys" data-chart-label aria-hidden="true">{items.map(([g, t]) => <span key={t} className="e2-ki"><svg viewBox="0 0 18 18" width="18" height="18">{g}</svg>{t}</span>)}</div>;
}

export function Block({ n, q, el, side, children, className }: { n: number; q: string; el: string; side?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`t2-block e2-block${className ? ` ${className}` : ""}`} data-el={el} data-step={n} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2>{side}</header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market (same grammar as TONIGHT / MAP / COMMAND v2) ---------- */
export function Band({ ds, cal, ms, small, ready }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="E2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="E2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="E2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="E2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. Most EP names are small and mid caps, so this is the mood the study block reads.`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="E2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`} /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>{small ? `large-cap mood · ${cells.length} sessions · today outlined` : `large-cap mood · last ${cells.length} sessions · today outlined`}</span></p>
      </div>
    </section>
  );
}

/* ---------- block 1: grouped waffle (how many of each) + verdict with the mood ---------- */
export function Holders({ R, all, lane, eff, large, onOpen, onState, stF, small }: { small?: boolean; R: EpEvent[]; all: StudyRow | null; lane: EpLane | null; eff: Mood | null; large: Mood | null; onOpen: (s: string) => void; onState: (s: HoldState) => void; stF: string }) {
  const G = waffleGroups(R), nAct = R.filter((e) => e.actionable).length, nHold = G[0]!.items.length;
  /* 1600: three groups side by side; 390: groups stacked, same dot size (re-flow, never scaled below legibility) */
  const cols = small ? 19 : 13, cell = small ? 18 : 16, gw = cols * cell, gap = 26, top = 34;
  const rowsOf = (g: { items: unknown[] }) => Math.max(1, Math.ceil(g.items.length / cols));
  const rows = Math.max(...G.map(rowsOf), 1);
  const yOff = G.map((_, gi) => (small ? G.slice(0, gi).reduce((a, g) => a + top + rowsOf(g) * cell + 8, 0) : 0));
  const W = small ? gw : G.length * gw + (G.length - 1) * gap, H = small ? yOff[G.length - 1]! + top + rowsOf(G[G.length - 1]!) * cell + 6 : top + rows * cell + 6;
  const share = brokeShare(all as { brk20?: number; n20?: number } | null);
  const v = epVerdict(lane, eff), vl = epVerdict(lane, large);
  return (
    <div className="e2-hold">
      <p className="e2-answer" data-el="E2-ANSWER">{`${nHold} of ${R.length} still hold the jump`}<span className="e2-win"> · last 60 sessions</span></p>
      <svg className="e2-waffle" data-el="E2-WAFFLE" viewBox={`0 0 ${W} ${H}`} width={W} height={H} role="img" aria-label={`One dot per stock that jumped in the last 60 sessions: ${G.map((g) => `${g.label} ${g.items.length}`).join(", ")}; ${nAct} ringed can still be bought`}>
        {G.map((g, gi) => {
          const x0 = small ? 0 : gi * (gw + gap), y0 = yOff[gi]!;
          const hover = `${ST_HOVER[g.state]}${g.state === "Broken" && share ? ` History: ${share}.` : ""} ${g.ringed} of these can still be bought. Click to show only these in the list.`;
          return (
            <g key={g.state} data-group={g.state} data-count={g.items.length}>
              <g className={`e2-glabel${stF === g.state ? " is-on" : ""}`} role="button" tabIndex={0} aria-pressed={stF === g.state} onClick={() => onState(g.state)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onState(g.state); } }}>
                <title>{hover}</title>
                <text x={x0} y={y0 + 14} className="e2-gl">{g.label}</text>
                <text x={x0} y={y0 + 30} className="e2-gn">{g.items.length}</text>
              </g>
              {g.items.map((e, k) => {
                const cx = x0 + (k % cols) * cell + cell / 2, cy = y0 + top + Math.floor(k / cols) * cell + cell / 2;
                return (
                  <g key={e.s + e.d} className="e2-hit" role="button" tabIndex={0} aria-label={`${e.s}, ${STATE_PLAIN[e.state]}`} data-ring={e.actionable ? "1" : "0"} onClick={() => onOpen(e.s)} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onOpen(e.s); } }}>
                    <title>{`${e.s}: jumped ${sgn(e.move, 0)}% on ${dm(e.d)} (${TYPE_PLAIN[e.type] ?? e.type}), ${STATE_PLAIN[e.state].toLowerCase()} today${e.actionable ? "; can still be bought" : ""}. Click for its chart.`}</title>
                    <Glyph state={e.state} ring={e.actionable} x={cx} y={cy} r={4.6} />
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
      <Key items={[[<Glyph state="Holding" x={9} y={9} r={4.2} />, "holding"], [<Glyph state="Pulled back" x={9} y={9} r={4.2} />, "pulled back"], [<Glyph state="Broken" x={9} y={9} r={4.2} />, "gave it back"], [<Glyph state="Holding" ring x={9} y={9} r={4.2} />, `ring = can still be bought (${nAct})`]]} />
      <p className="e2-verdict" data-el="E2-VERDICT" data-word={v.word}>
        <HoverTerm term={`Evidence ${v.evidence} · ${v.mood ?? "mood not read"}`} detail={`EP gap 8–12% lane, decision_strip.json by_mood.${v.mood}: ${v.number}`}><b>{v.word}</b></HoverTerm>
        <span>{` ${v.sentence}`}</span>
      </p>
      <div className="e2-act-row">
        <p className="e2-action" data-el="E2-ACTION">Watch the ones still holding.</p>
        <p className="e2-tier" data-el="E2-VERDICT-LARGE"><HoverTerm term={`Evidence ${vl.evidence} · ${vl.mood ?? "mood not read"}`} detail={`EP gap 8–12% lane, decision_strip.json by_mood.${vl.mood} (n ${vl.n ?? "–"}): ${vl.number}. Below 20 cases this reads "Not enough proof yet".`}>{`8–12% jumps, sunny markets (large caps today): ${vl.word.charAt(0).toLowerCase()}${vl.word.slice(1).replace(/ in sunny markets$/, "")}`}</HoverTerm></p>
      </div>
    </div>
  );
}

/* ---------- block 2: small multiples of the outcome ladder (in this state / all states) ---------- */
const SW = 180, SH = 132, PL = 8, PR = 8, PT = 22, PB = 20;
function MultPanel({ p, ym, first }: { p: Panel; ym: number; first: boolean }) {
  const x = (i: number) => PL + (i / 5) * (SW - PL - PR), y = (v: number) => PT + ((ym - v) / (2 * ym)) * (SH - PT - PB);
  const main = p.series[0];
  const label = main?.pts.find((q) => q.h === "D20");
  return (
    <svg className={`e2-mp${p.lane ? " is-lane" : ""}`} viewBox={`0 0 ${SW} ${SH}`} role="img" aria-label={`${p.label}: median return after buying at the next open, next day to 3 months`} data-panel={p.key} data-series={p.series.length}>
      {p.lane && <rect x={0.5} y={0.5} width={SW - 1} height={SH - 1} className="e2-lanebox" />}
      <text x={PL} y={14} className="e2-mt">{p.label}</text>
      <line x1={PL} x2={SW - PR} y1={y(0)} y2={y(0)} className="e2-zero" />
      {first && <><text x={PL} y={PT + 9} className="e2-yt">{`+${ym}%`}</text><text x={PL} y={SH - PB - 3} className="e2-yt">{`−${ym}%`}</text></>}
      {["D1", "D3", "D5", "D10", "D20", "D60"].map((h, i) => <text key={h} x={x(i)} y={SH - 5} className="e2-xt" textAnchor={i === 0 ? "start" : i === 5 ? "end" : "middle"}>{HORIZON_TICK[h]}</text>)}
      {!p.series.length && <text x={SW / 2} y={y(0) - 6} className="e2-none" textAnchor="middle">no cases</text>}
      {p.series.map((s) => {
        const pts = s.pts.map((q, i) => ({ ...q, i })).filter((q) => q.med != null && q.n > 0);
        const solid = pts.filter((q) => q.enough);
        const cy = (v: number) => y(Math.max(-ym, Math.min(ym, v)));
        /* one mood shown: shade the gap to zero, green above (kept going), rust below (faded); only solid points (20+ jumps) */
        const area = p.series.length === 1 && solid.length > 1 ? `M${x(solid[0]!.i)},${y(0)} ${solid.map((q) => `L${x(q.i)},${cy(q.med!)}`).join(" ")} L${x(solid[solid.length - 1]!.i)},${y(0)} Z` : null;
        return (
          <g key={s.router} className={`e2-ser s-${s.router.toLowerCase()}`} data-router={s.router}>
            {area && <><clipPath id={`e2u-${p.key}`}><rect x={0} y={0} width={SW} height={y(0)} /></clipPath><clipPath id={`e2d-${p.key}`}><rect x={0} y={y(0)} width={SW} height={SH} /></clipPath>
              <path d={area} className="e2-area-up" clipPath={`url(#e2u-${p.key})`} /><path d={area} className="e2-area-dn" clipPath={`url(#e2d-${p.key})`} /></>}
            {solid.length > 1 && <polyline points={solid.map((q) => `${x(q.i)},${y(Math.max(-ym, Math.min(ym, q.med!)))}`).join(" ")} className="e2-line" />}
            {pts.map((q) => <circle key={q.h} cx={x(q.i)} cy={y(Math.max(-ym, Math.min(ym, q.med!)))} r={q.enough ? 2.8 : 2.4} className={q.enough ? "e2-pt" : "e2-pt is-thin"} data-n={q.n}><title>{`${p.label}, ${s.word}, ${HORIZON_WORD[q.h]}: median ${sgn(q.med, 2)}% from the next-day open${q.win != null ? `, ${q.win}% of jumps up` : ""} (n ${q.n})${q.enough ? "" : ` · fewer than ${N_MIN} cases: not enough to read`}`}</title></circle>)}
          </g>
        );
      })}
      {label && label.enough && main && <text x={x(4)} y={y(Math.max(-ym, Math.min(ym, label.med!))) + (label.med! >= 0 ? -6 : 13)} className="e2-vl" textAnchor="middle">{`${sgn(label.med)}%`}</text>}
    </svg>
  );
}
export function Multiples({ ladder, eff, allStates, setAll }: { ladder: Ladder | null; eff: Mood | null; allStates: boolean; setAll: (b: boolean) => void }) {
  const here = eff ? MOOD_ROUTER[eff] ?? null : null;
  const routers = allStates ? [...SERIES_ORDER] : here ? [here] : [];
  const panels = useMemo(() => multiples(ladder, routers), [ladder, routers.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps
  const ym = yMax(panels);
  const win = `${monYear(ladder?.sample_window?.from)}–${monYear(ladder?.sample_window?.to)}`;
  return (
    <div className="e2-mult" data-el="E2-MULT" data-view={allStates ? "all" : "state"}>
      <p className="t2-list-h e2-scope" data-el="E2-MULT-SCOPE">
        <HoverTerm term="Which jumps" detail={`ep.json study.ladder: jumps shaped like an EP (news or not), bought at the next session's open, median return to each horizon. 'Bumpy' = the ladder's CHOPPY market-state cell, which also holds washout days (stormy is not split out yet). Sample ${ladder?.sample_window?.from ?? "?"} to ${ladder?.sample_window?.to ?? "?"}. Hollow dots: fewer than ${N_MIN} jumps. Full table with every cohort and entry in Full study.`}>
          {allStates ? `all states · each mood its own line · ${win}` : here ? `in this state · bumpy (choppy days) · bought at the next open · ${win}` : `mood not read · ${win}`}
        </HoverTerm>
      </p>
      <div className="e2-mgrid">{panels.map((p, i) => <MultPanel key={p.key} p={p} ym={ym} first={i === 0} />)}</div>
      <Key items={[
        [<line x1={0} x2={18} y1={9} y2={9} className="e2-line k-choppy" />, "bumpy"],
        ...(allStates ? [[<line x1={0} x2={18} y1={9} y2={9} className="e2-line k-expanding" />, "sunny"], [<line x1={0} x2={18} y1={9} y2={9} className="e2-line k-unknown" />, "mood not read"]] as [ReactNode, string][] : []),
        [<circle cx={9} cy={9} r={2.6} className="e2-pt is-thin" />, `fewer than ${N_MIN} jumps`],
        [<rect x={1} y={3} width={16} height={12} className="e2-lanebox" />, "the setup TONIGHT tracks"],
      ]} />
    </div>
  );
}

/* ---------- fit: a list shows only whole rows that fit above the drawer row; the rest sit behind "+N more" (no inner scroll) ---------- */
export const ROW_H = 23;
export function useFitRows(small: boolean, ready: boolean, reserve = 96): [React.RefObject<HTMLOListElement | null>, number] {
  const ref = useRef<HTMLOListElement | null>(null);
  const [n, setN] = useState(small ? 10 : 12);
  useLayoutEffect(() => {
    if (small) { setN(10); return; }
    const f = () => { const el = ref.current; if (!el) return; const top = el.getBoundingClientRect().top + window.scrollY; setN(Math.max(4, Math.floor((window.innerHeight - top - reserve) / ROW_H))); };
    f(); window.addEventListener("resize", f); return () => window.removeEventListener("resize", f);
  }, [small, reserve, ready]);
  return [ref, n];
}
export function MoreLine({ shown, total, what, onMore }: { shown: number; total: number; what: string; onMore: () => void }) {
  if (total <= shown) return <p className="e2-more is-none" aria-hidden="true" />;
  return <p className="e2-more"><button type="button" className="t2-open" data-el="E2-MORE" onClick={onMore}>{`+${total - shown} more · open all ${total}`}</button></p>;
}

/* ---------- block 3: can still be bought, ranked by distance to the stop, closest first.
   One shared stop line at the left; each name's dot sits at its distance (usual daily moves); the first daily move is shaded as the near zone. ---------- */
export const NEAR_ADR = 1;
export function BuyBars({ R, onOpen, small, limit, onMore, listRef }: { R: EpEvent[]; onOpen: (s: string) => void; small?: boolean; limit?: number; onMore?: () => void; listRef?: React.Ref<HTMLOListElement> }) {
  const VB = small ? 140 : 220, X0 = 6, XM = VB - 46, DZ = small ? 10 : 22; /* 390: narrower viewBox so labels keep 12 px instead of scaling down */
  const all = buyRows(R), rows = limit != null ? all.slice(0, limit) : all;
  if (!all.length) return <p className="t2-grey" data-el="E2-BUY">None can be bought today: no jump sits near its jump-day close.</p>;
  const mx = Math.max(2, ...all.map((e) => e.riskAdr ?? 0)), dmx = Math.max(5, ...all.map((e) => Math.abs(e.drift)));
  const sx = (v: number) => X0 + (Math.min(mx, Math.max(0, v)) / mx) * (XM - X0);
  return (
    <div className="e2-buy" data-el="E2-BUY">
      <p className="t2-list-h" data-rank-header>ranked by stop distance, closest first · all states (no per-mood data yet)</p>
      <div className="e2-bh" data-chart-label aria-hidden="true"><span /><span /><span>stop ┃ shaded = 1 usual day's move</span><span>since jump</span><span>delayed</span></div>
      <ol className="e2-blist" ref={listRef}>
        {rows.map((e, i) => {
          const near = (e.riskAdr ?? 99) <= NEAR_ADR, dw = (Math.min(dmx, Math.abs(e.drift)) / dmx) * (small ? 8 : 20), cx = sx(e.riskAdr ?? 0);
          return (
            <li key={e.s} className={`e2-brow${near ? " is-near" : ""}`} data-rank={i + 1} data-risk-adr={e.riskAdr ?? ""} data-drift={e.drift} title={`${e.s}: ${STATE_PLAIN[e.state].toLowerCase()}. Today's close down to the jump-day low (the stop) is ${e.risk.toFixed(1)}%, or ${e.riskAdr?.toFixed(2) ?? "–"} usual daily moves (ADR). ${sgn(e.drift)}% since the jump-day close.${e.delayed ? ` Delayed jump: still holding on day ${e.age}.` : ""}`}>
              <span className="e2-rk" data-chart-label>{i + 1}</span>
              <button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(e.s)}>{e.s}</button>
              <svg viewBox={`0 0 ${VB} 18`} className="e2-rbar" aria-hidden="true">
                <rect x={X0} y={0} width={sx(NEAR_ADR) - X0} height={18} className="e2-near" />
                <line x1={X0} x2={X0} y1={0} y2={18} className="e2-stop" />
                <line x1={X0} x2={cx} y1={9} y2={9} className="e2-dist" />
                <Glyph state={e.state} x={cx} y={9} r={4.6} />
                <text x={cx + 8} y={13} className="e2-bl">{`${e.risk.toFixed(0)}%`}</text>
              </svg>
              <svg viewBox={`0 0 ${small ? 64 : 90} 18`} className="e2-dbar" aria-hidden="true">
                <line x1={DZ} x2={DZ} y1={2} y2={16} className="e2-zero" /><rect x={e.drift >= 0 ? DZ : DZ - dw} y={5} width={Math.max(1, dw)} height={8} className={e.drift >= 0 ? "e2-up" : "e2-dn"} /><text x={small ? 22 : 50} y={13} className="e2-bl">{`${sgn(e.drift)}%`}</text>
              </svg>
              <svg viewBox="0 0 48 18" className="e2-late" aria-hidden="true">{e.delayed && <text x={2} y={13} className="e2-bl">{`day ${e.age}`}</text>}</svg>
            </li>
          );
        })}
      </ol>
      {limit != null && onMore && <MoreLine shown={rows.length} total={all.length} what="names" onMore={onMore} />}
    </div>
  );
}

/* ---------- block 4: every jump as a hold bar ---------- */
export function HoldBar2({ e }: { e: EpEvent }) {
  const lo = Math.min(e.l, e.close), hi = Math.max(e.h, e.close), sc = (v: number) => 8 + ((v - lo) / (hi - lo || 1)) * 184, cx = sc(e.close);
  return (
    <svg viewBox="0 0 200 18" className="e2-hb" role="img" aria-label={`Today's close against the jump day: ${STATE_PLAIN[e.state as HoldState]}`}>
      <title>{`Today's close ₹${e.close.toFixed(1)} against the jump day: low ₹${e.l.toFixed(1)} (the stop), 70% line ₹${e.hold.toFixed(1)}, high ₹${e.h.toFixed(1)}.`}</title>
      <rect x={sc(e.l)} y={6} width={Math.max(2, sc(e.h) - sc(e.l))} height={6} className="e2-hbr" />
      <line x1={sc(e.hold)} x2={sc(e.hold)} y1={2} y2={16} className="e2-hl" />
      <Glyph state={e.state as HoldState} x={cx} y={9} r={4.4} />
    </svg>
  );
}
export type TypF = "all" | "EP" | "Thrust"; export type StF = "all" | HoldState; export type ShowF = "all" | "act" | "grp"; export type SortF = "new" | "gap" | "vol";
export function JumpList({ list, total, nAct, nGrp, typ, setTyp, stF, setStF, show, setShow, sort, setSort, q, setQ, sel, onOpen, callWord, hoverExtra, limit, onMore, listRef }: {
  limit?: number; onMore?: () => void; listRef?: React.Ref<HTMLOListElement>;
  list: EpEvent[]; total: number; nAct: number; nGrp: number; typ: TypF; setTyp: (v: TypF) => void; stF: StF; setStF: (v: StF) => void; show: ShowF; setShow: (v: ShowF) => void; sort: SortF; setSort: (v: SortF) => void; q: string; setQ: (v: string) => void; sel: string | null; onOpen: (s: string) => void; callWord: (s: string) => string | null; hoverExtra: (s: string) => string;
}) {
  const SORT_WORD: Record<SortF, string> = { new: "newest first", gap: "biggest jump", vol: "most volume" };
  const [fOpen, setFOpen] = useState(false);
  const on = [typ !== "all", stF !== "all", show !== "all", sort !== "new", q.trim() !== ""].filter(Boolean).length;
  const rows = limit != null ? list.slice(0, limit) : list;
  return (
    <div className="e2-jl" data-el="E2-LIST">
      <p className="e2-fbar"><button type="button" className="t2-open" data-el="E2-FILTER" aria-expanded={fOpen} onClick={() => setFOpen(!fOpen)}>{on ? `filter · ${on} on` : "filter"}</button>
        {on > 0 && <button type="button" className="t2-open" onClick={() => { setTyp("all"); setStF("all"); setShow("all"); setSort("new"); setQ(""); }}>clear</button>}</p>
      {fOpen && <div className="e2-filters">
        <select className="e2-sel" aria-label="Which jumps" value={typ} onChange={(e) => setTyp(e.target.value as TypF)}><option value="all">all jumps</option><option value="EP">jumped on news</option><option value="Thrust">jumped without news</option></select>
        <select className="e2-sel" aria-label="Hold state" value={stF} onChange={(e) => setStF(e.target.value as StF)}><option value="all">any state</option><option value="Holding">holding</option><option value="Pulled back">pulled back</option><option value="Broken">gave it back</option></select>
        <select className="e2-sel" aria-label="Show" value={show} onChange={(e) => setShow(e.target.value as ShowF)}><option value="all">show all</option><option value="act">{`worth watching only (${nAct})`}</option><option value="grp">{`in the strongest groups (${nGrp})`}</option></select>
        <select className="e2-sel" aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value as SortF)}><option value="new">newest first</option><option value="gap">biggest jump</option><option value="vol">most volume</option></select>
        <input className="e2-sel e2-find" placeholder="find" aria-label="Find a stock" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>}
      <p className="t2-list-h" data-rank-header>{`sorted by ${SORT_WORD[sort]} · ${list.length} of ${total} · last 60 sessions · all states (no per-mood data yet)`}</p>
      <div className="e2-lh" data-chart-label aria-hidden="true"><span /><span /><span>jump-day low → high · tick = 70% line · glyph = today</span><span>jump</span></div>
      <ol className="e2-llist" ref={listRef}>
        {rows.map((e) => {
          const cw = callWord(e.s);
          return (
            <li key={e.s + e.d} className={`e2-lrow${sel === e.s ? " is-sel" : ""}`} data-state={e.state} data-act-row={e.actionable ? "1" : "0"} title={`${e.s}: jumped ${sgn(e.move, 0)}% on ${dm(e.d)} ${TYPE_PLAIN[e.type] ?? ""}${e.tag ? ` (${e.tag})` : ""}, ${e.rvol.toFixed(0)}× normal volume. ${ST_HOVER[e.state as HoldState]}${e.actionable ? " Can still be bought." : ""}${cw ? ` Call word: ${cw}.` : ""}${hoverExtra(e.s)}`}>
              <svg viewBox="0 0 18 18" className="e2-lg" aria-hidden="true"><Glyph state={e.state as HoldState} ring={e.actionable} x={9} y={9} r={4} /></svg>
              <button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(e.s)}>{e.s}</button>
              <HoldBar2 e={e} />
              <svg viewBox="0 0 44 18" className="e2-mv" aria-hidden="true"><text x={42} y={13} textAnchor="end" className="e2-bl">{`${sgn(e.move, 0)}%`}</text></svg>
            </li>
          );
        })}
      </ol>
      {!list.length && <p className="t2-grey">No jumps match. Clear the filters.</p>}
      {limit != null && onMore && <MoreLine shown={rows.length} total={list.length} what="jumps" onMore={onMore} />}
    </div>
  );
}

/* ---------- block 5: did the next day confirm? dot strip + two bars ---------- */
export function NextDay({ R, rows, onOpen }: { R: EpEvent[]; rows: StudyRow[]; onOpen: (s: string) => void }) {
  const D = day2(R), yes = D.filter((e) => e.ft).length, H = day2History(rows);
  const sp = 22, W = Math.max(200, D.length * sp + 4);
  const mx = Math.max(5, Math.abs(H?.yes.med ?? 0), Math.abs(H?.no.med ?? 0));
  const ZX = 120, bx = (v: number) => ZX + (v / mx) * 110;
  return (
    <div className="e2-nd" data-el="E2-D2">
      <p className="e2-ndh">{`${yes} of ${D.length} confirmed`}<span className="e2-win"> · jumps from the last 10 sessions</span></p>
      <svg viewBox={`0 0 ${W} 22`} className="e2-strip" style={{ maxWidth: W }} role="img" aria-label={`${yes} of ${D.length} recent jumps closed above the jump-day high the next day`}>
        {D.map((e, i) => (
          <g key={e.s + e.d} className="e2-hit" role="button" tabIndex={0} data-ft={e.ft ? "1" : "0"} onClick={() => onOpen(e.s)} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onOpen(e.s); } }}>
            <title>{`${e.s}, jumped ${dm(e.d)}: ${e.ft ? "confirmed the next day" : e.ft === false ? "no confirmation the next day" : "next day not known"}`}</title>
            <circle cx={11 + i * sp} cy={11} r={6.5} className={e.ft ? "e2-g-hold" : "e2-g-pb"} />
          </g>
        ))}
      </svg>
      <Key items={[[<circle cx={9} cy={9} r={5} className="e2-g-hold" />, "confirmed"], [<circle cx={9} cy={9} r={4.4} className="e2-g-pb" />, "no confirmation"]]} />
      {H ? (
        <>
          <div className="e2-ndbars" role="img" aria-label={H.sentence} title={`ep.json study.rows "Second day": returns measured from the day-2 close, median at 20 sessions. Confirmed n ${H.yes.n}, not confirmed n ${H.no.n}.`}>
            {([["confirmed", H.yes.med], ["not confirmed", H.no.med]] as const).map(([w, v]) => (
              <div key={w} className="e2-ndrow" data-chart-label>
                <span>{w}</span>
                <svg viewBox="0 0 180 18" className="e2-ndbar" aria-hidden="true">
                  <line x1={ZX} x2={ZX} y1={0} y2={18} className="e2-zero" />
                  {v != null && <><rect x={Math.min(ZX, bx(v))} y={2} width={Math.max(1, Math.abs(bx(v) - ZX))} height={14} className={v >= 0 ? "e2-up" : "e2-dn"} /><text x={v >= 0 ? bx(v) + 4 : ZX + 4} y={13} className="e2-bl">{`${sgn(v)}%`}</text></>}
                </svg>
              </div>
            ))}
          </div>
          <p className="e2-ndsay">{H.sentence}<span className="e2-win"> · all states (no per-mood data yet)</span></p>
        </>
      ) : <p className="t2-grey">Next-day history not in the study yet.</p>}
    </div>
  );
}

export { EP_V2_EXPLAIN };
