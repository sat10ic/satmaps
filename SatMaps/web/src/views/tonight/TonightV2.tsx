/* TONIGHT v2 (overhaul v2 grammar pass, 8 Nov 2026). Brief: design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md.
   One question: tonight, in ten minutes, what does the market say, what works in it, who is on my list, what do I do at the open?
   Band (state ribbon + two-tier mood) then four blocks in the routine's order, all visible at once; drawers hold the depth.
   No black bars, no chips, no tables, no pills. Blue only on ACT (theme/act.css, [data-act="1"]): an order count above zero.
   9 Nov repair (design/agent_briefs/_V2_TONIGHT_REVIEW_2026-11-09.md, brief section "9 Nov repair"): null counts read "not read tonight",
   own ribbon with gaps and a split today tile, block 3 = sign strips, block 4 = order meter + data-scaled rulers, scope words, backdrop marks. */
import { WatchStrip } from "@/components/dash/WatchStrip";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { HoverTerm } from "@/components/HoverTerm";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { toast } from "@/components/foundation/GlobalKeys";
import { usePeDoc } from "@/components/pe/PeEngine";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { useFreshness } from "@/components/freshness/Freshness";
import { breadthSentence, breadthWord, TONIGHT_V2_EXPLAIN, PHASE_WORDS } from "@/lib/plain";
import { sizeWords } from "@/lib/regimeSay";
import { tierHeadline, MOOD_OF_STATE, STATE_WORD, type CalSession, type DeskLane, type Mood } from "@/lib/deskData";
import { actionLine, backdropMarks, capBars, capMeter, laneV2, lanesV2, laneWhy, liftX, missingLines, openVerdict, pinRuler, ribbonV2, rulerScale, signsWithoutData, sizeStop, SIZE_STOPS, type LaneV2, type LedgerLane, type PaperView } from "@/lib/tonightV2";
import { excCells, usePresence, unusualCount, type Presence } from "@/lib/presence";
import { unusualRows, pinModel, lastWeekdays, loadDone, markDone, hindFace, moreLine } from "@/lib/tonight";
import { SPECIAL_SESSIONS } from "@/lib/specialSessions";
import { useDecisions, drMap } from "@/lib/useDecisions";
import { toggleSymbol, usePins } from "@/lib/mylist";
import { ignoreKey } from "@/lib/keys";
import { laneEvidence, type DecisionStripDoc } from "./DecisionStrip";
import { BackdropStrip, CapMeterView, CoachStrip, PinRulerView, SignStrip, TonightRibbon, useCoach } from "./TonightV2Parts";
import { edgeAction, type EdgeBookFile } from "@/views/desk/EdgeBook";
import { useJson } from "@/views/desk/Router";
import "./tonight-v2.css";

type Strip = Omit<DecisionStripDoc, "lanes" | "state"> & { state: DecisionStripDoc["state"] & { effective_state?: string | null }; tonight_mood?: { mood?: string; effective_mood?: string; large_cap_mood?: string } | null; lanes: (DeskLane & { examples: string[] })[] | null };
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number }; backdrop?: Record<string, { word?: string | null; not_covered?: string } | undefined> | null; backdrop_sentence?: string | null }
interface Ledgers { lanes?: Record<string, LedgerLane> }
interface PosFile { asof?: string; positions?: { symbol?: string; s?: string; trade?: { close?: number }; levels?: { catastrophic?: { level?: number } | null; trading_stop?: number | null }; decision?: { state?: string | null; headline?: string } }[]; guardrails?: { trade_caps?: { today?: { count?: number; cap?: number }; entries_left_next_session?: number | null; entries_blocked?: boolean | null } } }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const BLOCKS = [1, 2, 3, 4] as const;

import { TileRow, TilesProvider, useTile } from "../../components/dash/ScreenTiles";
import "../../components/dash/screen-cards.css";
const cap1 = (w: string) => w.charAt(0).toUpperCase() + w.slice(1);
const T_TILES = ["size", "breadth", "works", "buyers", "watch", "entries"];
export function TonightV2({ onNav }: { onNav: (tab: string) => void }) {
  const ds = usePeDoc<Strip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json"), ms = usePeDoc<MState>("market_state.json");
  const led = usePeDoc<Ledgers>("lane_ledgers.json"), pos = usePeDoc<PosFile>("positions_copilot.json");
  const { brake, snipes } = useRegimeEngine(); const { P, failed } = usePresence(); const dr = useDecisions(); const pins = usePins(); const F = useFreshness();
  const small = useSmall(); const coach = useCoach();
  const [open, setOpen] = useState<string | null>(null);
  const [cur, setCur] = useState<number>(1);
  const [doneDays, setDoneDays] = useState<string[]>(() => loadDone());
  const curRef = useRef(cur); curRef.current = cur;
  const go = useCallback((d: number) => { const n = Math.max(1, Math.min(4, curRef.current + d)); setCur(n); document.querySelector<HTMLElement>(`[data-el=T2-B${n}]`)?.focus(); }, []);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (ignoreKey(e)) return; if (e.key === "n") { e.preventDefault(); go(1); } else if (e.key === "N") { e.preventDefault(); go(-1); } };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  }, [go]);
  const session = F?.expected ?? P?.session ?? ds.doc?.session ?? "";
  return (
    <div className="satmaps-app t2-root" data-screen="tonight-v2">
      <div className="sm-root"><Masthead current="tonight" onNav={onNav} /></div>
      <HonestyLine screen="tonight" el="T-HON" what="tonight's routine" doText="four questions, about ten minutes" files={["decision_strip.json", "mood_calendar.json", "lane_ledgers.json", "presence.json"]} primary="decision_strip.json" />
      <TilesProvider><main className="t2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} />
        <TileRow order={T_TILES} el="T2-TILES" />
        <div className="t2-grid">
          <Block n={1} cur={cur} setCur={setCur} q="What does the market say?" side="">
            <Weather ds={ds.doc} mult={snipes?.sizeMultiplier ?? null} brake={brake} coach={coach} />
          </Block>
          <Block n={2} cur={cur} setCur={setCur} q={`What works in ${moodName(ds.doc)} markets?`} side="" open={["lab", "LAB"]} onNav={onNav}>
            <Lanes ds={ds.doc} led={led.doc} onOpen={setOpen} small={small} />
          </Block>
          <Block n={3} cur={cur} setCur={setCur} q="Who had big buyers today?" side="" open={["command", "COMMAND"]} onNav={onNav}>
            <Unusual P={P} failed={failed} drm={drMap(dr)} onOpen={setOpen} />
          </Block>
          <Block n={4} cur={cur} setCur={setCur} q="What do I do at the open?" side="" open={["holdings", "HOLDINGS"]} onNav={onNav}>
            <Open ds={ds.doc} P={P} pins={pins} drm={drMap(dr)} pos={pos.doc} posReady={pos.ready} session={session} doneDays={doneDays} onDone={() => session && setDoneDays(markDone(session))} onOpen={setOpen} />
          </Block>
        </div>
        <Drawers ds={ds.doc} P={P} coach={coach} />
      </main></TilesProvider>
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

const moodName = (ds: Strip | null): string => MOOD_OF_STATE[ds?.state.effective_state ?? ds?.state.small_mid_state ?? ""] ?? "these";

function Block({ n, cur, setCur, q, side, open, onNav, children }: { n: number; cur: number; setCur: (n: number) => void; q: string; side: string; open?: [string, string]; onNav?: (t: string) => void; children: ReactNode }) {
  return (
    <section className={`t2-block${cur === n ? " is-cur" : ""}`} data-el={`T2-B${n}`} data-step={n} tabIndex={-1} onFocus={() => setCur(n)} aria-label={q}>
      <header className="t2-bh">
        <h2><span className="t2-num">{n}</span>{q}</h2>
        {side && <span className="t2-side">{side}</span>}
        {open && onNav && <button type="button" className="t2-open" onClick={() => onNav(open[0])} aria-label={`open ${open[1]}`}>{open[1]} →</button>}
      </header>
      {children}
    </section>
  );
}

/* ---------- band: where is the market, is it changing ---------- */
function Band({ ds, cal, ms, small, ready }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? ds?.session ?? "");
  /* today's tile: top = effective (small/mid) mood, bottom = large-cap mood (decision_strip.tonight_mood) */
  const effMood = ((ds?.tonight_mood?.effective_mood as Mood | undefined) ?? (eff ? MOOD_OF_STATE[eff] : undefined)) ?? null;
  const largeMood = ((ds?.tonight_mood?.large_cap_mood ?? ds?.tonight_mood?.mood) as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null);
  const cells = useMemo(() => (cal?.sessions ? ribbonV2(cal.sessions, tonight, small ? 40 : 120, { mood: effMood, large: largeMood, router, phase }) : []), [cal, tonight, small, effMood, largeMood, router, phase]);
  const marks = useMemo(() => backdropMarks(ms), [ms]);
  const gaps = cells.filter((c) => c.kind === "gap").length;
  if (!ready) return <section className="t2-band" data-el="T2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="T2-BAND"><p className="t2-grey">Market read not built tonight · no new buys until it is.</p></section>;
  return (
    <section className="t2-band" data-el="T2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="T2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`${tierHeadline(eff, "small")}. decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${ds?.tonight_mood?.effective_mood ? `tonight_mood.effective_mood = ${ds.tonight_mood.effective_mood}` : ""}`}>Small and mid caps: {effMood ?? "not read"}</HoverTerm></p>
        <p className="t2-h2" data-el="T2-HEAD-LARGE" title={`${tierHeadline(router, "large")}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}${ms?.backdrop_sentence ? `\nBackdrop: ${ms.backdrop_sentence} (market_state.json backdrop_sentence)` : ""}`}>large caps {largeMood ?? "not read"}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` day ${days}` : ""}</p>
        <BackdropStrip marks={marks} sentence={ms?.backdrop_sentence ?? null} />
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <TonightRibbon cells={cells} effWord={effMood ?? "not read"} largeWord={largeMood ?? "not read"} /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap"><span data-chart-label><i className="sw m-sunny" />sunny</span><span data-chart-label><i className="sw m-bumpy" />bumpy</span><span data-chart-label><i className="sw m-stormy" />stormy</span>{gaps > 0 && <span data-chart-label title={`${gaps} weekday sessions after the calendar's last row have no mood recorded (mood_calendar.json)`}><i className="sw is-gap" />not recorded</span>}<span title="Each past cell = that session's large-cap mood (mood_calendar.json, basis router). Tonight's tile: top = small and mid caps, bottom = large caps.">large-cap mood · today: small/mid over large</span></p>
      </div>
    </section>
  );
}

/* ---------- block 1: size, breadth, large vs small, coach lanes ---------- */
function Weather({ ds, mult, brake, coach }: { ds: Strip | null; mult: number | null; brake: ReturnType<typeof useRegimeEngine>["brake"]; coach: { teacher: string; fired: number }[] | null }) {
  const m = mult ?? (brake?.active == null ? null : brake.active ? brake.strikeMultiplier ?? 0.5 : 1);
  const sw = sizeWords(m, brake), stop = sizeStop(m);
  const pct = ds?.state.pct_above_50d ?? null, caps = capBars(ds?.state);
  const stopW = stop == null ? null : SIZE_STOPS[Math.round(stop)]?.word ?? null;
  useTile("size", stopW ? { label: "Size for a new buy", short: "Buy size", value: cap1(stopW), sub: stopW === "full" ? "your usual amount a trade" : stopW === "none" ? "no new buys tonight" : `a ${stopW} of your usual amount a trade`, tone: stopW === "full" ? "teal" : stopW === "none" ? "amber" : "ink" } : null);
  useTile("breadth", pct == null ? null : { label: "Stocks above their 50-day average", short: "Above 50-day", value: String(Math.round(pct)), unit: "100", sub: `${breadthWord(pct)} · weak under 40, strong over 60` });
  if (!ds && m == null) return <p className="t2-grey">Weather not read tonight · no new buys until it is.</p>;
  const maxAbs = Math.max(5, ...caps.map((c) => Math.abs(c.pct)));
  return (
    <div className="t2-w">
      <p className="t2-size" data-el="T2-SIZE-WORD"><HoverTerm term="Size guidance" detail={`${sw.face}. ${sw.hover}`}>{sw.face.split(":")[0]}</HoverTerm></p>
      <svg className="t2-meter" data-el="T2-SIZE" viewBox="0 0 400 34" role="img" aria-label={`Size tonight: ${sw.face}`}>
        <line x1="12" x2="388" y1="12" y2="12" stroke="var(--hair-strong)" strokeWidth="2" />
        {SIZE_STOPS.map((s, i) => <g key={s.word}><line x1={12 + i * 125.3} x2={12 + i * 125.3} y1="6" y2="18" stroke="var(--text)" /><text data-chart-label x={12 + i * 125.3} y="31" textAnchor={i === 0 ? "start" : i === 3 ? "end" : "middle"}>{s.word}</text></g>)}
        {stop != null && <circle cx={12 + stop * 125.3} cy="12" r="7" fill="var(--text)" />}
      </svg>
      <p className="t2-line" data-el="T2-BREADTH-WORD"><HoverTerm term={`Breadth ${pct == null ? "not read" : Math.round(pct)} of 100`} detail={`${breadthSentence(pct)}. 785-name list, share above the 50-day average, today. Weak below 40, mixed 40–60, strong above 60.`}>{pct == null ? "Breadth not read today" : `${Math.round(pct)} of 100 above 50-day average: ${breadthWord(pct)}`}</HoverTerm></p>
      {pct != null && (
        <svg className="t2-breadth" data-el="T2-BREADTH" viewBox="0 0 400 34" role="img" aria-label={`${Math.round(pct)} of 100 above the 50-day average today: ${breadthWord(pct)}`}>
          <rect x="12" y="7" width="376" height="10" fill="var(--sunken)" /><rect x={12 + 0.6 * 376} y="7" width={0.4 * 376} height="10" fill="var(--hair)" />
          {[0, 40, 60, 100].map((v) => <g key={v}><line x1={12 + v * 3.76} x2={12 + v * 3.76} y1="3" y2="21" stroke="var(--text)" /><text data-chart-label x={12 + v * 3.76} y="32" textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}
          <circle cx={12 + Math.max(0, Math.min(100, pct)) * 3.76} cy="12" r="7" fill="var(--text)" />
        </svg>
      )}
      <div className="t2-w2">
        {caps.length > 0 && (
          <div className="t2-caps" data-el="T2-CAPS" title="1 month: decision_strip.json state.nifty_1m_pct (Nifty 50, large caps) and state.smallcap_1m_pct (Smallcap 250)">
            <svg viewBox="0 0 280 50" role="img" aria-label={caps.map((c) => `${c.label} ${c.pct.toFixed(1)} percent over the last month`).join(", ")}>
              <line x1="92" x2="92" y1="0" y2="46" stroke="var(--text)" />
              {caps.map((c, i) => {
                /* 9 Nov repair: the bar stops at 120 units so the end label ("+12.4%") stays inside the 280-unit box (92 + 120 + label), also at 390 */
                const w = (Math.abs(c.pct) / maxAbs) * 120, y = 4 + i * 23;
                return <g key={c.key}>
                  <text data-chart-label x="0" y={y + 12}>{c.label}</text>
                  <rect x={c.pct >= 0 ? 92 : 92 - w} y={y} width={w} height="15" className={c.pct >= 0 ? "t2-up" : "t2-down"} />
                  <text data-chart-label x={c.pct >= 0 ? 96 + w : 88 - w} y={y + 12} textAnchor={c.pct >= 0 ? "start" : "end"}>{c.pct >= 0 ? "+" : "−"}{Math.abs(c.pct).toFixed(1)}%</text>
                </g>;
              })}
            </svg>
            <p className="t2-cap-w">1 month</p>
          </div>
        )}
        <CoachStrip cols={coach} />
      </div>
    </div>
  );
}

/* ---------- block 2: what works in this mood (one click: all states) ---------- */
const MOODS: Mood[] = ["sunny", "bumpy", "stormy"];
function Lanes({ ds, led, onOpen, small }: { ds: Strip | null; led: Ledgers | null; onOpen: (s: string) => void; small: boolean }) {
  const [all, setAll] = useState(false);
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const mood = eff ? MOOD_OF_STATE[eff] ?? null : null;
  const lv = ds?.lanes?.length && mood ? lanesV2(ds.lanes, mood, led?.lanes) : null, nW = lv ? lv.proof.filter((x) => x.works).length : 0, nL = lv ? lv.proof.length + lv.thin.length : 0;
  useTile("works", lv ? { label: `Setup types that work in ${mood} markets`, short: "Setups working", value: String(nW), unit: String(nL), sub: `${lv.proof.length - nW} being tested · ${lv.thin.length} without enough proof`, tone: nW ? "teal" : "amber" } : null);
  if (!ds || !ds.lanes?.length || !mood) return <p className="t2-grey" data-el="T2-LANES">No study by mood yet · built when the nightly conditions setups by state.</p>;
  const { proof, thin } = lanesV2(ds.lanes, mood, led?.lanes);
  const asof = proof[0]?.asof ?? thin.find((x) => x.asof)?.asof ?? null;
  const since = [...proof, ...thin].map((x) => x.paper?.since).filter(Boolean).sort()[0] ?? null;
  const byId = new Map(ds.lanes.map((l) => [l.id, l]));
  const scopeBtn = <button type="button" className="t2-scope" data-el="T2-SCOPE" aria-pressed={all} onClick={() => setAll((v) => !v)}>{all ? "this state only" : "all states"}</button>;
  return (
    <div className={`t2-lanes${all ? " is-all" : ""}`} data-el="T2-LANES" data-scope={all ? "all" : "state"}>
      <p className="t2-list-h" data-rank-header title={`Lift studied over 20 sessions after the signal, studies to ${asof ?? "?"}; paper entries since ${since ?? "?"} (lane_ledgers.json)`}>
        {all ? "all states" : <span title={`State: ${STATE_WORD[eff!] ?? eff} (decision_strip.json state.effective_state)`}>in this state</span>} · studies to {short(asof)} · ranked by proof · {scopeBtn}
      </p>
      <div className="t2-lgrid t2-lgrid-h" aria-hidden="true">
        <span />
        {all ? <span className="t2-mood3">{MOODS.map((m) => <span key={m} data-chart-label className={m === mood ? "is-now" : ""}>{m}</span>)}</span> : <span className="t2-axis"><span data-chart-label>worse than random</span><span data-chart-label>better</span></span>}
        <span data-chart-label>paper entries</span><span data-chart-label>names tonight</span>
      </div>
      {proof.map((r) => <LaneRowV2 key={r.id} r={r} onOpen={onOpen} all={all ? MOODS.map((m) => laneV2(byId.get(r.id)!, m, led?.lanes)) : null} now={mood} />)}
      {thin.length > 0 && <p className="t2-thin-h" title="fewer than 20 cases in this mood">Not enough proof yet in {mood} markets</p>}
      {thin.map((r) => <LaneRowV2 key={r.id} r={r} onOpen={onOpen} thin all={all ? MOODS.map((m) => laneV2(byId.get(r.id)!, m, led?.lanes)) : null} now={mood} />)}
      <p className="t2-legend"><span className="t2-lk" data-chart-label><span className="t2-key-bar" />lift vs random</span><span className="t2-lk" data-chart-label><span className="t2-dot open" />open</span><span className="t2-lk" data-chart-label><span className="t2-dot void" />could not score</span><span className="t2-lk" data-chart-label><span className="t2-dot won" />won</span><span className="t2-lk" data-chart-label><span className="t2-dot lost" />lost</span>{small ? null : null}</p>
    </div>
  );
}
const short = (d: string | null | undefined): string => {
  if (!d) return "not read";
  const t = new Date(`${d}T00:00:00Z`);
  return Number.isNaN(t.getTime()) ? d : `${t.getUTCDate()} ${t.toLocaleString("en-GB", { month: "short", timeZone: "UTC" })}`;
};
function LiftBar({ r }: { r: LaneV2 }) {
  const zero = liftX(0);
  if (!(r.proof && r.mean != null)) return <span className="t2-hatch" aria-label="not enough proof yet" title={r.hover} />;
  return (
    <svg viewBox="0 0 100 14" preserveAspectRatio="none" className="t2-lift" aria-label={`${r.verdict}: ${r.mean >= 0 ? "+" : ""}${r.mean} normal days over random, ${r.n} cases`}>
      <line x1={zero} x2={zero} y1="0" y2="14" stroke="var(--text)" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
      {r.lo != null && r.hi != null && <line x1={liftX(r.lo)} x2={liftX(r.hi)} y1="7" y2="7" stroke="var(--text)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />}
      <rect x={Math.min(zero, liftX(r.mean))} y="3" width={Math.abs(liftX(r.mean) - zero)} height="8" className={r.works ? "is-works" : "is-ink"} />
    </svg>
  );
}
function LaneRowV2({ r, onOpen, thin, all, now }: { r: LaneV2; onOpen: (s: string) => void; thin?: boolean; all: LaneV2[] | null; now: Mood }) {
  return (
    <div className={`t2-lgrid t2-lane${thin ? " is-thin" : ""}`} data-lane={r.id} data-n={r.n ?? ""} title={r.hover}>
      <span className="t2-lname">
        <span className="t2-ln">{r.name}</span>
        {!thin && !all && <span className={`t2-verdict${r.works ? " is-works" : ""}`}>{r.verdict}</span>}
      </span>
      <span className="t2-ltrack">
        {all ? <span className="t2-mood3">{all.map((x, i) => <span key={MOODS[i]} className={MOODS[i] === now ? "is-now" : ""} title={`${MOODS[i]}: ${x.verdict}${x.n != null ? ` (${x.n} cases)` : ""}`}><LiftBar r={x} /></span>)}</span> : <LiftBar r={r} />}
      </span>
      <Paper p={r.paper} />
      <span className="t2-tn">
        {r.tonight == null ? <span className="t2-nr" data-el="T2-NOTREAD" title="decision_strip.json lanes[].tonight_count is null: this lane's list was not built tonight">not read tonight</span> : <>
          <span className="t2-sq" aria-label={`${r.tonight} tonight`}>{Array.from({ length: Math.min(r.tonight, 10) }, (_, i) => <i key={i} />)}{r.tonight > 10 && <b>+</b>}</span>
          <em data-chart-label>{r.tonight}</em>
        </>}
        {/* the unusual-buying lane's names are block 3's rows: not repeated here (they stay in the row hover) */}
        <span className="t2-names">{(r.id === "PRESENCE" ? [] : r.names).slice(0, 2).map((s) => <button type="button" key={s} className="t2-sym" onClick={() => onOpen(s)}>{s}</button>)}</span>
      </span>
    </div>
  );
}
function Paper({ p }: { p: PaperView | null }) {
  if (!p) return <span className="t2-paper is-none" title="No paper ledger for this lane yet (lane_ledgers.json)" aria-label="no paper entries yet"><i /></span>;
  return (
    <span className="t2-paper" data-el="T2-PAPER" title={`${p.total} paper entries since ${p.since ?? "?"}: ${p.won} won, ${p.lost} lost, ${p.open} open, ${p.void} could not be scored. 20 dots share them out by count.`}>
      {p.dots.map((d, i) => <i key={i} className={`t2-dot ${d}`} />)}
    </span>
  );
}

/* ---------- block 3: who had big buyers (rank = score; the row's picture = its ten signs) ---------- */
const SIGN_NAME: Record<string, string> = { dvz: "delivery", tz: "ticket size" };
function Unusual({ P, failed, drm, onOpen }: { P: Presence | null; failed: boolean; drm: ReturnType<typeof drMap>; onOpen: (s: string) => void }) {
  const nActT = P ? unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 99).filter((x) => x.act).length : 0;
  useTile("buyers", P ? { label: "Stocks with unusual buying today", short: "Unusual buying", value: String(unusualCount(P)), sub: nActT === 0 ? "none is a buy yet" : `${nActT} ready to buy`, tone: nActT ? "teal" : "ink" } : null);
  if (!P) return <p className="t2-grey">{failed ? "Big-buyer scan did not run tonight." : "Big-buyer scan loading."}</p>;
  const rows = unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 6);
  if (!rows.length) return <p className="t2-grey">Quiet day: no stock had unusual buying today.</p>;
  const nAct = unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 99).filter((x) => x.act).length;
  const row = (s: string) => P.rows.find((r) => r.s === s);
  const nd = signsWithoutData(P.rows as never);
  const maxOn = Math.max(...rows.map((r) => r.n));
  return (
    <div className="t2-un" data-el="T2-UNUSUAL">
      <p className="t2-list-h" data-rank-header title="presence.json carries no mood tag per row yet, so this list is pooled across moods">ranked by big-buyer score · all states (no per-mood data yet)</p>
      <ol className="t2-rank">
        {rows.map((r, i) => {
          const pr = row(r.sym), sc = Math.round((pr?.score ?? 0) * 100);
          return (
            <li key={r.sym} className={`t2-rrow${r.n === maxOn ? " is-top" : ""}`} data-rank={i + 1} data-signs={r.n} title={`${r.sym}: ${r.reason}${r.risk ? ` · ${r.risk}` : ""} · ${r.call.toLowerCase()} · big-buyer score ${sc} of 100\n${r.hover}`}>
              <button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(r.sym)}>{r.sym}</button>
              {pr ? <SignStrip cells={excCells(pr)} noData={nd} /> : <span />}
              <span className="t2-rv" data-chart-label title="big-buyer score, of 100 (presence.json rows[].score)">{sc}</span>
            </li>
          );
        })}
      </ol>
      <p className="t2-sub3" title={`${unusualCount(P)} names had unusual buying today (presence.json counts) · each square is one of 10 signs, measured against the stock's own normal · end number = big-buyer score of 100`}>
        <span className="t2-lk" data-chart-label><i className="t2-sk is-on" />sign on</span>
        {nd.length > 0 && <span className="t2-nd" data-el="T2-NODATA"><i className="t2-sk is-nd" />no data: {nd.map((k) => SIGN_NAME[k] ?? k).join(", ")}</span>}
        <span>{unusualCount(P)} names · {nAct === 0 ? "none a buy yet" : `${nAct} ready to buy`}</span>
      </p>
    </div>
  );
}

/* ---------- block 4: what do I do at the open (verdict + order meter + per-name rulers) ---------- */
function Open({ ds, P, pins, drm, pos, posReady, session, doneDays, onDone, onOpen }: {
  ds: Strip | null; P: Presence | null; pins: string[]; drm: ReturnType<typeof drMap>; pos: PosFile | null; posReady: boolean; session: string; doneDays: string[]; onDone: () => void; onOpen: (s: string) => void;
}) {
  const ebDoc = useJson<EdgeBookFile>("edge_book.json"); const ebAct = ebDoc ? edgeAction(ebDoc) : null;
  const models = pins.map((s) => pinModel(s, P, drm.get(`PRESENCE:${s}`), false));
  const nOrders = models.filter((m) => m.act).length;
  const meter = capMeter(pos?.guardrails?.trade_caps, nOrders);
  const v = openVerdict(models.length, nOrders, meter);
  useTile("entries", meter ? { label: "New trades allowed tomorrow", short: "Trades free", value: String(meter.left), unit: String(meter.cap), sub: nOrders > 0 ? `${nOrders} pinned and ready` : "no order lined up", tone: meter.blocked ? "amber" : "ink" } : null);
  const held = pos?.positions ?? [];
  /* the strip includes weekend special sessions (lib/specialSessions.ts) and tonight's own session, so a Muhurat Sunday can be marked done */
  const days = session ? lastWeekdays(session, 20, [session, ...Object.keys(SPECIAL_SESSIONS)]) : [];
  const doneToday = !!session && doneDays.includes(session);
  const dcr = (s: string) => P?.rows.find((r) => r.s === s)?.parts?.dcr ?? null;
  /* empty state: tonight's top three big-buyer names with their own levels, ready to pin (block 3's order) */
  const ghosts = models.length === 0 && P ? unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 3).map((u) => pinModel(u.sym, P, drm.get(`PRESENCE:${u.sym}`), false)) : [];
  const list = models.length ? models : ghosts;
  const rulers = list.map((m) => pinRuler(m.entry, m.stop, m.entry != null && P?.rows.find((r) => r.s === m.sym)?.entry?.level === m.entry ? dcr(m.sym) : null));
  const scale = rulerScale(rulers);
  return (
    <div className="t2-open-b">
      <div className="t2-ov">
        <p className="t2-ow" data-el="T2-ORDERS" {...(nOrders > 0 ? { "data-act": "1" } : {})} title={meter ? `Trades today ${pos?.guardrails?.trade_caps?.today?.count ?? 0} of ${meter.cap} (daily cap, positions_copilot.json guardrails.trade_caps.today) · ${meter.left} left for the next session` : "Trade log not read"}>{v.word}</p>
        {meter ? <span className="t2-capw"><CapMeterView m={meter} /><span className="t2-cap-w" title={`${meter.left} of ${meter.cap} daily entries free for the next session`}>{meter.left}/{meter.cap} entries free</span></span> : <span className="t2-grey">daily cap not read</span>}
      </div>
      <p className="t2-act" data-el="T2-ACTION" data-src={ebAct ? "edge_book" : "decision_strip"} title={ebAct && ds?.sentence.implication ? `The nightly's own line, kept for reference: ${actionLine(ds.sentence.implication)} It is not shown because the tested table disagrees with it.` : undefined}>{models.length > 0 ? `${v.why} ` : ""}{ebAct ?? actionLine(ds?.sentence.implication)}</p>
      <div className={`t2-my${models.length ? "" : " is-empty"}`} data-el="T2-MYLIST" data-pinned={models.length}>
        <span className="t2-k">{models.length ? "My list" : "Watch list"}</span>
        <div className="t2-myb">
          {/* dashboard pass (11 Nov): with nothing pinned, the block shows the DESK's watch list (conviction.json), not a second ranking */}
          {models.length === 0 && <WatchStrip n={3} onOpen={onOpen} el="T2-WATCH" />}
          {models.length > 0 && list.length > 0 && (
            <ul className="t2-pins">{list.map((m, i) => (
              <li key={m.sym} title={`${m.hover}\n${m.risk} · ${m.reason}`} className={models.length ? "" : "is-ghost"} data-el={models.length ? "T2-PIN" : "T2-GHOST"}>
                <button type="button" className="t2-sym" onClick={() => onOpen(m.sym)}>{m.sym}</button>
                <PinRulerView r={rulers[i] ?? null} scale={scale} ghost={!models.length} />
                {models.length ? <button type="button" className="t2-unpin" onClick={() => toast(toggleSymbol(m.sym).toast)} aria-label={`Unpin ${m.sym}`}>unpin</button>
                  : <button type="button" className="t2-unpin" onClick={() => toast(toggleSymbol(m.sym).toast)} aria-label={`Pin ${m.sym}`} title={`Pin ${m.sym}`}>+</button>}
              </li>))}
            </ul>
          )}
          {models.length > 0 && list.length > 0 && <p className="t2-legend t2-rk"><span className="t2-lk" data-chart-label><i className="t2-rs" />stop</span><span className="t2-lk" data-chart-label><i className="t2-rc" />close</span><span className="t2-lk" data-chart-label><i className="t2-re" />entry</span><span className="t2-lk" data-chart-label>scale 0–{scale}%</span></p>}
        </div>
      </div>
      <div className="t2-my" data-el="T2-HOLD">
        <span className="t2-k">Holdings</span>
        {!posReady ? <span className="t2-grey">loading</span> : !pos ? <span className="t2-grey">holdings file not read tonight</span> : held.length === 0 ? <span className="t2-grey" title="positions_copilot.json holds no positions">none on file</span> : (
          <ul className="t2-pins">{held.map((h) => {
            const sym = h.symbol ?? h.s ?? "?", stop = h.levels?.catastrophic?.level ?? h.levels?.trading_stop ?? null, close = h.trade?.close ?? null;
            const gap = stop != null && close ? Math.max(0, ((close - stop) / close) * 100) : null;
            return <li key={sym} title={h.decision?.headline ?? ""}><button type="button" className="t2-sym" onClick={() => onOpen(sym)}>{sym}</button><span className="t2-gap"><i style={{ width: `${Math.min(100, (gap ?? 0) * 5)}%` }} /></span><span className="t2-risk">{gap == null ? "no stop on file" : `stop ${gap.toFixed(0)}% below today`}</span></li>;
          })}</ul>
        )}
      </div>
      <div className="t2-done" data-el="T2-DONE">
        <span className="t2-dstrip" aria-label="Finished evenings, last 20 sessions">{days.map((x) => <i key={x} className={doneDays.includes(x) ? "is-on" : ""} title={`${x}${SPECIAL_SESSIONS[x] ? ` · ${SPECIAL_SESSIONS[x]}` : ""}`} data-date={x} />)}</span>
        <span className="t2-cap" title="Finished evenings, last 20 sessions (weekdays plus special sessions)">done · last 20</span>
        <button type="button" className="t2-donebtn" onClick={onDone} disabled={!session || doneToday}>{doneToday ? "Done ✓" : "Mark done"}</button>
      </div>
    </div>
  );
}

/* ---------- drawers: the depth, closed; plain words, one mood word set ---------- */
function Drawers({ ds, P, coach }: { ds: Strip | null; P: Presence | null; coach: { teacher: string; fired: number }[] | null }) {
  const s = ds?.sentence, lanes = ds?.lanes ?? [];
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null, router = ds?.state.router ?? null;
  const mood = (eff ? MOOD_OF_STATE[eff] : undefined) ?? null, large = router ? MOOD_OF_STATE[router] ?? null : null;
  const miss = missingLines(ds?.missing as Record<string, string> | undefined, lanes);
  return (
    <div className="t2-drawers" data-el="T2-DRAWERS">
      <p className="coherence-explainer t2-explain" data-explains="tonight">{TONIGHT_V2_EXPLAIN}</p>
      <div className="t2-drow">
        <details className="t2-drawer"><summary>Why this state</summary>
          <div className="t2-dbody" data-el="T2-WHY">
            <p title={s?.header ?? ""}>{s ? `Small and mid caps ${mood ?? "not read"}; large caps ${large ?? "not read"}${ds?.state.large_caps ? `, ${ds.state.large_caps}` : ""}.` : "Market read unavailable tonight."}</p>
            <p>{s?.numbers ?? "Numbers not read."}</p><p>{s?.implication ? actionLine(s.implication) : "No implication until the market read is complete."}</p>
            <ul>{lanes.map((l) => <li key={l.id} title={laneEvidence(l as never)}><b>{laneV2(l, mood ?? "bumpy", null).name}</b> · {mood ? laneWhy(l, mood) : "mood not read"}</li>)}</ul>
            <p>{ds?.forward_paper?.text ?? "Forward paper not read."}</p>
            {miss.map((m) => <p key={m}>{m}</p>)}
            <a href="#market">Open the full market picture ▸</a>
          </div>
        </details>
        <details className="t2-drawer"><summary>Engine tonight</summary>
          <div className="t2-dbody" data-el="T2-ENGINE">
            {coach == null ? <p>Teacher setups loading.</p> : coach.length === 0 ? <p>Teacher setups not built tonight.</p> : (
              <ul className="t2-eng">{coach.map((c) => <li key={c.teacher}><a href="#market?panel=state">{c.teacher}</a> · <b>{c.fired}</b> setup-stock fires today</li>)}</ul>
            )}
            <p>All four are being tested: none is a proven entry. Open MARKET for the switchboard.</p>
          </div>
        </details>
        <details className="t2-drawer"><summary>All values</summary>
          <div className="t2-dbody" data-el="T2-VALUES">
            <ul>{lanes.map((l) => <li key={l.id}><b>{laneV2(l, mood ?? "bumpy", null).name}</b> · names tonight: {typeof l.tonight_count === "number" ? l.tonight_count : "not read tonight"}{MOODS.map((m) => <div key={m} title={`${l.by_mood?.[m]?.word ?? "no row"} · ${l.by_mood?.[m]?.number ?? ""}`}>{laneWhy(l, m)}</div>)}</li>)}</ul>
            {P && <><p>{hindFace(P.hindcast)}</p><p>{moreLine(P, 6)}</p></>}
            <p>F&amp;O ban list: not tracked yet (design/data/feeds/fo_ban.jsonl is not served to the app).</p>
          </div>
        </details>
        <span className="t2-keys" title="p pins the name under the cursor · n / N next or previous block · ? shows every key" aria-label="keys: p pin, n next block, ? all keys">⌨ ?</span>
      </div>
    </div>
  );
}
