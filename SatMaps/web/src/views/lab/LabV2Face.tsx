/* LAB v2 face (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_LAB_2026-11.md.
   One question: is the edge working, and how sure are we? Band, hero sentence, four blocks (ladder, lane x mood, study forest, live ledger).
   Evidence words (PROVEN / PROMISING / UNTESTED / CONTRADICTED) belong on this face only. No black bars, no stamps; tables live in the drawers. */
import { useMemo, useState, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, STATE_WORD, type CalSession, type DeskLane, type Mood } from "@/lib/deskData";
import { PHASE_WORDS } from "@/lib/plain";
import { brakeLine, type BrakeLike } from "@/lib/regimeSay";
import { ladder, heroSentence, paperRace, moodRows, studyRows, ledgerRows, RUNGS, MOODS, type LaneLike, type LedgerLaneLike, type MoodRow, type StudyLike, type StateRowLike, type SnipeWin, type Rung } from "./labV2";
import "./lab-v2.css";

export interface LabStrip { session?: string; state?: { router?: string | null; effective_state?: string | null; small_mid_state?: string | null; phase?: string | null }; tonight_mood?: { mood?: string } | null; lanes?: DeskLane[] | null }
export interface LabCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface LabLedger { asof: string; records: number; counted: number; voided: number; firstSession: string; byState: Record<string, StateRowLike>; byMood?: Record<string, { last40?: SnipeWin }>; curve: Record<string, [string, number, number][]>; brake?: BrakeLike & { sessions?: number; minSessions?: number }; definition?: string }

export const LAB_V2_EXPLAIN = "Lift = gain over random picks, in normal days · per ₹1 risked = result after costs · paper = logged before the open, scored later";

const short = (d: string | null | undefined): string => {
  if (!d) return "not read";
  const t = new Date(`${d}T00:00:00Z`);
  return Number.isNaN(t.getTime()) ? d : `${t.getUTCDate()} ${t.toLocaleString("en-GB", { month: "short", timeZone: "UTC" })}${d.slice(0, 4) !== "2026" ? ` ${d.slice(0, 4)}` : ""}`;
};
const sg = (v: number, d = 2) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
const pos = (v: number, [a, b]: [number, number]) => ((Math.max(a, Math.min(b, v)) - a) / (b - a)) * 100;
const fmtN = (n: number) => n.toLocaleString("en-IN");

export function Block({ n, q, children, wide }: { n: number; q: string; children: ReactNode; wide?: boolean }) {
  return (
    <section className={`lb2-block${wide ? " is-wide" : ""}`} data-el={`LB2-B${n}`} aria-label={q}>
      <header className="lb2-bh"><h2><span className="lb2-num">{n}</span>{q}</h2></header>
      {children}
    </section>
  );
}

/* ---------- band ---------- */
/* Shared with the clean look (LabClean): the band's hover detail and its ribbon cells, one source for both. */
export const bandDetail = (ds: LabStrip, eff: string | null, phase: string | null): string =>
  `decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds.state?.small_mid_state}. "In this state" on this page means this mood.${phase ? ` Phase: ${PHASE_WORDS[phase] ?? phase.toLowerCase()} (market_state.json).` : ""}`;
export function labRibbon(ds: LabStrip | null, cal: LabCal | null, phase: string | null, count: number) {
  const router = ds?.state?.router ?? null, tonight = String(cal?.tonight_session ?? ds?.session ?? "");
  return cal?.sessions ? buildRibbon(cal.sessions, tonight, count, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : [];
}
export function LabBand({ ds, cal, phase, small }: { ds: LabStrip | null; cal: LabCal | null; phase: string | null; small: boolean }) {
  const router = ds?.state?.router ?? null, eff = ds?.state?.effective_state ?? ds?.state?.small_mid_state ?? null;
  const cells = useMemo(() => labRibbon(ds, cal, phase, small ? 40 : 120), [cal, small, ds, phase]);
  if (!ds) return <section className="lb2-band" data-el="LB2-BAND"><p className="lb2-grey">Market read not loaded.</p></section>;
  return (
    <section className="lb2-band" data-el="LB2-BAND">
      <div className="lb2-head">
        <p className="lb2-h1" data-el="LB2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={bandDetail(ds, eff, phase)}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="lb2-h2" data-el="LB2-HEAD-LARGE">{tierHeadline(router, "large")}</p>
      </div>
      <div className="lb2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label="Large-cap mood by session, today outlined at the right" /> : <p className="lb2-grey">Mood history not built yet.</p>}
        <p className="lb2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

export function LabHero({ lanes }: { lanes: LaneLike[] }) {
  return <p className="lb2-hero" data-el="LB2-HERO">{heroSentence(lanes)}</p>;
}

/* ---------- block 1: evidence ladder + paper race ---------- */
const RUNG_TIP: Record<Rung, string> = {
  PROVEN: "Proven: passed the live test on fillable, machine-checked paper trades (enough trades, range above zero, last 12 months not negative).",
  PROMISING: "Promising: a study found a lift in a mood; not live-tested yet.",
  UNTESTED: "Untested: no live verdict yet. A pooled study near zero is unproven, not rejected.",
  CONTRADICTED: "Contradicted: live forward paper says it does not work. Only live paper can put an idea here.",
};
export const raceHover = (R: ReturnType<typeof paperRace>): string =>
  `lane_ledgers.json: ${fmtN(R.frozen)} paper entries frozen before the open in ${R.lanesWithEntries} of ${R.lanes} ledgers since ${R.since ?? "?"}; ${fmtN(R.scored)} scored, ${fmtN(R.open)} still open, ${fmtN(R.unscorable)} could not be scored. An idea needs ${20} scored fills before its live verdict can speak.`;
export function Ladder({ lanes, ledgers }: { lanes: LaneLike[]; ledgers: Record<string, LedgerLaneLike> | null }) {
  if (!lanes.length) return <p className="lb2-grey" data-el="LB2-LADDER">Lane list not loaded · nothing on this block is read yet.</p>;
  const L = ladder(lanes), R = paperRace(ledgers);
  const seg = (k: number) => (R.frozen ? (k / R.frozen) * 100 : 0);
  return (
    <div className="lb2-ladder" data-el="LB2-LADDER" data-total={L.total}>
      <p className="lb2-list-h" data-rank-header>all states (no per-mood paper yet) · one square per idea, sorted by paper entries</p>
      {RUNGS.map((k) => (
        <div key={k} className={`lb2-rung r-${k.toLowerCase()}`} data-rung={k} data-count={L.rungs[k].length} title={RUNG_TIP[k]}>
          <span className="lb2-rword" data-chart-label>{k} · {L.rungs[k].length}</span>
          <span className="lb2-sqs">
            {L.rungs[k].length === 0 && <span className="lb2-empty" aria-label="no idea on this rung yet" />}
            {L.rungs[k].map((s) => <i key={s.id} className={`lb2-sq${s.hasLedger && s.waiting > 0 ? " is-wait" : ""}${s.mark ? ` m-${s.mark}` : ""}`} data-lane={s.id} title={s.hover} />)}
          </span>
        </div>
      ))}
      <p className="lb2-legend" data-chart-label><i className="lb2-sq is-wait" /> paper entries waiting <i className="lb2-sq" /> no paper entries <i className="lb2-sq m-history-no" /> a history study said no <i className="lb2-sq m-history-studied" /> studied in history</p>
      <div className="lb2-race" data-el="LB2-RACE" data-frozen={R.frozen} data-open={R.open} data-scored={R.scored} data-unscorable={R.unscorable}
        title={raceHover(R)}>
        <span className="lb2-k">Paper since {short(R.since)}</span>
        <span className="lb2-stack" aria-label={`${R.scored} scored, ${R.open} open, ${R.unscorable} could not be scored`}>
          <i className="s-scored" style={{ width: `${seg(R.scored)}%` }} /><i className="s-open" style={{ width: `${seg(R.open)}%` }} /><i className="s-void" style={{ width: `${seg(R.unscorable)}%` }} />
        </span>
        <span className="lb2-rlab" data-chart-label>{fmtN(R.scored)} scored · {fmtN(R.open)} waiting · {fmtN(R.unscorable)} unscorable</span>
        <span className="lb2-k">Scored, best idea</span>
        <span className="lb2-need" aria-label={`best idea has ${R.bestScored} of 20 scored fills`}><i style={{ width: `${Math.min(100, (R.bestScored / 20) * 100)}%` }} /></span>
        <span className="lb2-rlab" data-chart-label>{R.bestScored} of 20 needed</span>
      </div>
    </div>
  );
}

/* ---------- block 2: lane x mood heat strip ---------- */
const LIFT_D: [number, number] = [-1, 3], R_D: [number, number] = [-1.1, 0.5];
export function MoodStrip({ ds, ledger }: { ds: LabStrip | null; ledger: LabLedger | null }) {
  const [all, setAll] = useState(false);
  const eff = ds?.state?.effective_state ?? ds?.state?.small_mid_state ?? null;
  const today: Mood | null = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const rows = moodRows(ds?.lanes, ledger?.byMood ?? null, today);
  if (!rows.length) return <p className="lb2-grey" data-el="LB2-MOOD">No study by mood yet · built when the nightly conditions setups by state.</p>;
  const asof = rows.map((r) => r.asof).filter(Boolean).sort()[0] ?? null;
  /* Visual-standard amendment: a row with no drawable cell in any mood collapses into one quiet line (names kept, nothing hidden). */
  const drawn = rows.filter((r) => r.cells.some((c) => c.tone !== "thin")), empty = rows.filter((r) => r.cells.every((c) => c.tone === "thin"));
  return (
    <div className="lb2-mood" data-el="LB2-MOOD" data-scope={all ? "all" : "state"}>
      <div className="lb2-mh">
        <p className="lb2-list-h" data-rank-header>
          {all ? "all states" : <span title={`State: ${STATE_WORD[eff ?? ""] ?? eff} (decision_strip.json state.effective_state)`}>in this state ({today ?? "not read"})</span>} · studies to {short(asof)} · ledger last 40 trades · sorted by cases
        </p>
        <button type="button" className="lb2-scope" data-el="LB2-SCOPE" onClick={() => setAll((v) => !v)} aria-pressed={all}>{all ? "this state" : "all states"}</button>
      </div>
      <div className="lb2-mgrid lb2-mgrid-h" data-chart-label>
        <span />
        {MOODS.map((m) => <span key={m} className={`lb2-mcol${m === today ? " is-today" : ""}`}>{m}{m === today ? " · now" : ""}</span>)}
      </div>
      <p className="lb2-unit" data-el="LB2-UNIT-LIFT" data-chart-label>number = gain over random picks 20 sessions later, in normal days (study, history to {short(asof)})</p>
      {drawn.filter((r) => r.unit !== "R").map((r) => <MoodRowV key={r.id} r={r} today={today} all={all} />)}
      {empty.length > 0 && <p className="lb2-mempty" data-el="LB2-MOOD-EMPTY" data-rows={empty.map((r) => r.id).join(",")} title={empty.map((r) => r.cells.map((c) => c.hover).join(" | ")).join("\n")}>No cases in any mood yet: <span data-chart-label>{empty.map((r) => r.name).join(" · ")}</span></p>}
      {drawn.some((r) => r.unit === "R") && <p className="lb2-unit" data-el="LB2-UNIT-R" data-chart-label>number = average result per ₹1 risked after costs, last 40 trades in that mood (live ledger)</p>}
      {drawn.filter((r) => r.unit === "R").map((r) => <MoodRowV key={r.id} r={r} today={today} all={all} />)}
      <p className="lb2-legend" data-chart-label><i className="lb2-cellkey t-thin" /> Not enough proof yet (fewer than 20 cases) <i className="lb2-cellkey t-up" /> PROMISING <i className="lb2-cellkey t-ink" /> UNTESTED · dot = average, line = likely range, dashed = zero</p>
    </div>
  );
}
function MoodRowV({ r, today, all }: { r: MoodRow; today: Mood | null; all: boolean }) {
  const D = r.unit === "R" ? R_D : LIFT_D;
  return (
    <div className={`lb2-mgrid lb2-mrow${r.unit === "R" ? " is-ledger" : ""}`} data-row={r.id} title={r.hover}>
      <span className="lb2-mname" data-chart-label>{r.name}</span>
      {r.cells.map((c) => (
        <span key={c.mood} className={`lb2-cell t-${c.tone}${c.mood === today ? " is-today" : ""}${!all && c.mood !== today ? " is-dim" : ""}`} data-mood={c.mood} data-n={c.n ?? ""} data-thin={c.tone === "thin" ? "1" : undefined} title={c.hover}>
          <span className={`lb2-ctop${c.word ? ` w-${c.word.toLowerCase()}` : ""}`} data-chart-label>{c.word ? `${c.word} · ` : ""}{c.n ?? 0} {r.unit === "R" ? "trades" : "cases"}</span>
          <span className="lb2-cbot">
            <span className="lb2-ctrack">
              <i className="lb2-zero" style={{ left: `${pos(0, D)}%` }} />
              {c.mean != null && c.lo != null && c.hi != null && <i className="lb2-wh" style={{ left: `${pos(c.lo, D)}%`, width: `${pos(c.hi, D) - pos(c.lo, D)}%` }} />}
              {c.mean != null && <i className="lb2-dot" style={{ left: `${pos(c.mean, D)}%` }} />}
            </span>
            {c.mean != null && <span className="lb2-clab" data-chart-label>{sg(c.mean)}</span>}
          </span>
        </span>
      ))}
    </div>
  );
}

/* ---------- block 3: study forest ---------- */
const F_D: [number, number] = [-0.5, 0.7];
export function Forest({ studies }: { studies: StudyLike[] }) {
  const rows = studyRows(studies);
  if (!rows.length) return <p className="lb2-grey" data-el="LB2-FOREST">Study list not loaded.</p>;
  const ticks = [-0.4, -0.2, 0, 0.2, 0.4, 0.6];
  return (
    <div className="lb2-forest" data-el="LB2-FOREST" data-studies={rows.length}>
      <p className="lb2-list-h" data-rank-header>all states (studies are pooled) · near zero = unproven, not rejected · sorted as filed</p>
      {rows.map((r) => (
        <div key={r.id} className="lb2-frow" data-study={r.id} data-fams={r.fams.length} title={r.hover}>
          <span className="lb2-fname" data-chart-label>{r.name}</span>
          <span className="lb2-ftrack">
            <i className="lb2-zero" style={{ left: `${pos(0, F_D)}%` }} />
            {r.lo != null && r.hi != null && <i className="lb2-wh" style={{ left: `${pos(r.lo, F_D)}%`, width: `${pos(r.hi, F_D) - pos(r.lo, F_D)}%` }} />}
            {r.fams.map((f) => <i key={f.label} className="lb2-fam" style={{ left: `${pos(f.mean, F_D)}%` }} title={f.hover} />)}
            {r.mean != null && <i className="lb2-dot" data-mean={r.mean} style={{ left: `${pos(r.mean, F_D)}%` }} />}
            {r.countText && <span className="lb2-fcount" data-chart-label>{r.countText}</span>}
          </span>
          <span className="lb2-fend" data-chart-label>{r.word} · {r.n != null ? `${fmtN(r.n)} cases` : r.countText ? "count only" : "no case count"}</span>
        </div>
      ))}
      <div className="lb2-frow lb2-faxis" data-chart-label aria-hidden="true">
        <span>per ₹1 risked, after costs</span>
        <span className="lb2-ftrack">{ticks.map((t) => <b key={t} style={{ left: `${pos(t, F_D)}%` }}>{t === 0 ? "0" : sg(t, 1)}</b>)}</span>
        <span><i className="lb2-dot is-key" /> study <i className="lb2-fam is-key" /> its cells</span>
      </div>
    </div>
  );
}

/* ---------- block 4: live ledger ---------- */
const L_D: [number, number] = [-1.1, 0.5];
export const brakeRule = (L: LabLedger): string =>
  `Rule: when the last ${L.brake?.window ?? 40} resolved strike-window buys average below zero, new size in the strike window is cut to ×${L.brake?.strikeMultiplier ?? 0.5}. It needs at least ${L.brake?.minTrades ?? 20} trades and ${L.brake?.minSessions ?? 15} sessions to speak. ${L.brake?.reason ?? ""}`;
export const curveHover = (curve: [string, number, number][]): string =>
  `Rolling average result of resolved strike-window buys, ${curve[0]?.[0]} to ${curve[curve.length - 1]?.[0]} (snipe_ledger_summary.json curve.STRIKE). Under zero the brake would cut new size once it has enough sessions.`;
export function LedgerFace({ L, failed }: { L: LabLedger | null; failed: boolean }) {
  if (!L) return <p className="lb2-grey" data-el="LB2-LEDGER">{failed ? "Ledger not built tonight." : "Loading the ledger…"}</p>;
  const rows = ledgerRows(L.byState);
  const curve = L.curve.STRIKE ?? [], v = curve.map((p) => p[1]);
  const lo = Math.min(-0.05, ...v), hi = Math.max(0.05, ...v), y = (x: number) => 30 - ((x - lo) / (hi - lo)) * 28;
  const brake = brakeLine(L.brake);
  return (
    <div className="lb2-ledger" data-el="LB2-LEDGER" data-rows={rows.length}>
      <p className="lb2-brake" data-el="LB2-BRAKE" title={brakeRule(L)}>{brake ?? "No brake read yet."}</p>
      <p className="lb2-list-h">all states · since {short(L.firstSession)} · last 40 trades against all history</p>
      {rows.map((r) => (
        <div key={r.key} className={`lb2-drow2${r.key === "STRIKE" ? " is-hero" : ""}`} data-day={r.key} title={r.hover}>
          <span className="lb2-fname" data-chart-label>{r.label} · {fmtN(r.n)}</span>
          <span className="lb2-ftrack">
            <i className="lb2-zero" style={{ left: `${pos(0, L_D)}%` }} />
            {r.lo != null && r.hi != null && <i className="lb2-wh" style={{ left: `${pos(r.lo, L_D)}%`, width: `${pos(r.hi, L_D) - pos(r.lo, L_D)}%` }} />}
            {r.last != null && <i className="lb2-link" style={{ left: `${Math.min(pos(r.all, L_D), pos(r.last, L_D))}%`, width: `${Math.abs(pos(r.all, L_D) - pos(r.last, L_D))}%` }} />}
            <i className="lb2-dot is-hollow" style={{ left: `${pos(r.all, L_D)}%` }} />
            {r.last != null && <i className="lb2-dot" style={{ left: `${pos(r.last, L_D)}%` }} />}
          </span>
          <span className="lb2-fend" data-chart-label>{r.last != null ? `${sg(r.last)} lately` : "no recent trades"}</span>
        </div>
      ))}
      <div className="lb2-drow2 lb2-faxis" data-chart-label aria-hidden="true">
        <span><i className="lb2-dot is-hollow is-key" /> all history <i className="lb2-dot is-key" /> last 40</span>
        <span className="lb2-ftrack">{[-1, -0.5, 0].map((t) => <b key={t} style={{ left: `${pos(t, L_D)}%` }}>{t === 0 ? "0" : sg(t, 1)}</b>)}</span>
        <span>per ₹1 risked</span>
      </div>
      {v.length >= 2 ? (
        <div className="lb2-spark" data-el="LB2-BRAKE-CURVE" title={curveHover(curve)}>
          <svg viewBox="0 0 100 32" preserveAspectRatio="none" role="img" aria-label="Strike-window rolling average against zero">
            <line x1="0" x2="100" y1={y(0)} y2={y(0)} stroke="var(--text)" strokeDasharray="2 2" strokeWidth="1" vectorEffect="non-scaling-stroke" />
            <polyline fill="none" stroke="var(--text)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" points={v.map((x, i) => `${(i / (v.length - 1)) * 100},${y(x)}`).join(" ")} />
          </svg>
          <span className="lb2-rlab" data-chart-label>strike-window average · {short(curve[0]?.[0])} to {short(curve[curve.length - 1]?.[0])} · dashed = zero · now {sg(v[v.length - 1]!)}</span>
        </div>
      ) : <p className="lb2-grey">No strike history yet.</p>}
      <p className="lb2-foot" title={L.definition}>{fmtN(L.counted)} counted of {fmtN(L.records)} records · {L.voided} voided</p>
    </div>
  );
}
