/* IPO v2 face (brief design/ux_overhaul/briefs/V2_IPO_2026-11.md): band (two-tier mood + StateRibbon), block frame,
   block 2 (does an IPO-base buy work in this mood: bar with whisker per mood) and block 3 (the others, stacked bar).
   The small-multiple tiles (IpoNearCards.tsx NearCard) stay the hero. Rules not boxes; no blue (IPO has no ACT on the face). */
import { useMemo, useState, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type CalSession, type Mood, type DeskLane } from "@/lib/deskData";
import { liftOf, liftX } from "@/lib/tonightV2";
import { moodVerdictWord, PHASE_WORDS } from "@/lib/plain";

export interface IpoStrip {
  state: { router?: string; phase?: string; small_mid_state?: string; effective_state?: string | null };
  tonight_mood?: { mood?: string } | null;
  lanes?: (DeskLane & { action?: string; state_used?: string })[];
}
export interface IpoCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface IpoMState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }

/* "bounce" reads as jargon on the checker list; the plain word, as on MAP */
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" };
export const IPO_LANE_ID = "IPO_SHALLOW_NARROW";
export const N_PROOF = 20;
const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
const short = (d: string | null | undefined) => (d ? new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }) : "");

export function Block({ n, q, el, side, children, className }: { n: number; q: string; el: string; side?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`t2-block i2-block${className ? ` ${className}` : ""}`} data-el={el} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2>{side}</header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market (same grammar as TONIGHT / MAP / COMMAND v2) ---------- */
export function IpoBand({ ds, cal, ms, small, ready, hover }: { ds: IpoStrip | null; cal: IpoCal | null; ms: IpoMState | null; small: boolean; ready: boolean; hover: string }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="I2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="I2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="I2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="I2-HEAD-SMALL" data-state={eff ?? ""}><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${hover}`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="I2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`} /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- block 2: does buying an IPO base work in this mood? (decision_strip lane IPO_SHALLOW_NARROW, by_mood) ---------- */
export interface MoodRow { mood: Mood; n: number | null; mean: number | null; lo: number | null; hi: number | null; verdict: string; works: boolean; proof: boolean; asof: string | null; hover: string }
export function moodRows(lane: (DeskLane & { action?: string }) | null | undefined): MoodRow[] {
  if (!lane?.by_mood) return [];
  return MOODS.flatMap((mood) => {
    const bm = lane.by_mood?.[mood];
    if (!bm) return [];
    const n = typeof bm.n === "number" ? bm.n : null;
    const { mean, lo, hi } = liftOf(bm.number);
    const verdict = moodVerdictWord(bm.word, mood, n);
    const proof = n != null && n >= N_PROOF && mean != null && !bm.insufficient;
    return [{ mood, n, mean, lo, hi, verdict, works: proof && verdict.startsWith("Works"), proof, asof: bm.asof ?? null, hover: `${bm.word ?? ""} · ${bm.number ?? ""} (decision_strip.json lanes[${lane.id}].by_mood.${mood})` }];
  });
}
/* "PILOT 0.25×" -> "pilot at a quarter of normal size" (display of lanes[].action; no sizing rule changes) */
export function actionWords(action: string | null | undefined): string | null {
  const m = /^\s*([A-Z]+)\s*([\d.]+)\s*×/.exec(action ?? "");
  if (!m) return action ? action.toLowerCase() : null;
  const k = Number(m[2]); const amt = k === 0.25 ? "quarter" : k === 0.5 ? "half" : k === 1 ? "full" : `${k}×`;
  return `${m[1]!.toLowerCase()} at ${amt} size`;
}

function LiftBar({ r }: { r: MoodRow }) {
  const zero = liftX(0);
  if (!r.proof || r.mean == null) return <span className="t2-hatch i2-hatch" title={r.hover} />;
  return (
    <svg viewBox="0 0 100 14" preserveAspectRatio="none" className="t2-lift" aria-label={`${r.verdict}: ${r.mean >= 0 ? "+" : ""}${r.mean} daily ranges over random picks, ${r.n} cases`}>
      <line x1={zero} x2={zero} y1="0" y2="14" stroke="var(--text)" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
      {r.lo != null && r.hi != null && <line x1={liftX(r.lo)} x2={liftX(r.hi)} y1="7" y2="7" stroke="var(--text)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />}
      <rect x={Math.min(zero, liftX(r.mean))} y="3" width={Math.abs(liftX(r.mean) - zero)} height="8" className={r.works ? "is-works" : "is-ink"} />
    </svg>
  );
}

/* The lane is one IPO base class (shallow narrow). The question names it, the row keeps the name in every view, and a line says how many
   of tonight's tiles are that class (review F3). */
export const LANE_CLASS = "SHALLOW_NARROW";
export function IpoMoodBlock({ ds, tiles }: { ds: IpoStrip | null; tiles: { baseClass?: string | null }[] }) {
  const [all, setAll] = useState(false);
  const lane = ds?.lanes?.find((l) => l.id === IPO_LANE_ID) ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const mood = (eff ? MOOD_OF_STATE[eff] : undefined) ?? null;
  const rows = moodRows(lane);
  const shown = all ? rows : rows.filter((r) => r.mood === mood);
  const asof = rows.find((r) => r.asof)?.asof ?? null;
  const act = actionWords(lane?.action);
  const k = tiles.filter((t) => t.baseClass === LANE_CLASS).length;
  const q = `Does the shallow-narrow base work in ${mood ?? "this"} markets?`;
  return (
    <Block n={2} q={q} el="I2-B2" side={rows.length > 1 ? <button type="button" className="i2-scope" aria-pressed={all} onClick={() => setAll(!all)} data-el="I2-ALLSTATES">{all ? "this state only" : "all states"}</button> : null}>
      {!lane || !rows.length ? <p className="t2-grey">No IPO lane by mood yet · built when the nightly conditions IPO studies by state.</p> : <>
        <p className="t2-list-h" data-scope={all ? "all" : "state"}>{all ? "all states" : "in this state"} · studies to {short(asof)}</p>
        <div className="i2-lanes" data-el="I2-LANE">
          {shown.map((r) => (
            <div key={r.mood} className={`i2-lrow${r.mood === mood ? " is-now" : ""}`} data-mood={r.mood} data-n={r.n ?? ""} title={r.hover}>
              <span className="i2-lname" data-el="I2-LCLASS">Shallow narrow{all ? <>, <b>{r.mood}</b></> : null}</span>
              <span className="i2-ltrack"><LiftBar r={r} /></span>
              <span className={`t2-verdict${r.works ? " is-works" : ""}`}>{r.verdict}</span>
              <span className="i2-n" data-chart-label>{r.n ?? 0} cases</span>
            </div>))}
          <p className="t2-cap i2-axis" data-chart-label><span>bar = gain over random picks 20 sessions later, in daily ranges · line = likely range · centre rule = no better than random</span></p>
        </div>
        <p className="i2-line" data-el="I2-LANE-TONIGHT" title={`decision_strip.json lanes[${lane.id}].tonight_count = ${lane.tonight_count}${lane.action ? `; action = ${lane.action}${act ? ` (${act})` : ""}` : ""}. Tiles of this class above: ${k} of ${tiles.length} (ipo.json items[].baseClass).`}>{lane.tonight_count} shallow-narrow setups tonight; {k ? `${k} of the ${tiles.length}` : `none of the ${tiles.length}`} tiles</p>
      </>}
      <p className="i2-line i2-rule" data-el="I2-YOUNG"><HoverTerm term="Young listings (web/tools/build_ipo.py)" detail="Under 5 sessions old: verdict forced to Watch ('listing week'), and the breakout flag cannot fire. A base under 5 sessions old gets no class, so its breakout is not permitted. Average daily range (ADR) needs 5 sessions; rules that use it stay off until then. Tightness band for the right side of a base = the larger of 12% or 2.2× its own ADR. The 5% near-zone and 15% wait-zone are fixed for every listing.">Young listings: watch-only for 5 sessions; no breakout before a 5-session base; tightness band max(12%, 2.2× daily range).</HoverTerm></p>
    </Block>
  );
}

