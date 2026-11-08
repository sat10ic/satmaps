/* TONIGHT v2 (overhaul v2 grammar pass, 8 Nov 2026). Brief: design/ux_overhaul/briefs/V2_TONIGHT_2026-11.md.
   One question: tonight, in ten minutes, what does the market say, what works in it, who is on my list, what do I do at the open?
   Band (state ribbon + two-tier mood) then four blocks in the routine's order, all visible at once; drawers hold the depth.
   No black bars, no chips, no tables, no pills. Blue only on ACT (theme/act.css, [data-act="1"]): an order count above zero. */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { toast } from "@/components/foundation/GlobalKeys";
import { TonightTeacherSummary } from "@/components/pe/PeLinks";
import { usePeDoc } from "@/components/pe/PeEngine";
import { useRegimeEngine } from "@/components/regime/RegimeClock";
import { useFreshness } from "@/components/freshness/Freshness";
import { breadthSentence, breadthWord, TONIGHT_V2_EXPLAIN, PHASE_WORDS } from "@/lib/plain";
import { sizeWords } from "@/lib/regimeSay";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, STATE_WORD, type CalSession, type DeskLane, type Mood } from "@/lib/deskData";
import { actionLine, capBars, lanesV2, liftX, LIFT_MAX, LIFT_MIN, sizeStop, SIZE_STOPS, type LaneV2, type LedgerLane, type PaperView } from "@/lib/tonightV2";
import { usePresence, unusualCount, type Presence } from "@/lib/presence";
import { unusualRows, pinModel, lastWeekdays, loadDone, markDone, hindFace, moreLine } from "@/lib/tonight";
import { useDecisions, drMap } from "@/lib/useDecisions";
import { toggleSymbol, usePins } from "@/lib/mylist";
import { ignoreKey } from "@/lib/keys";
import { laneEvidence, type DecisionStripDoc } from "./DecisionStrip";
import { TonightRuler } from "./TonightView";
import "./tonight-v2.css";

type Strip = Omit<DecisionStripDoc, "lanes" | "state"> & { state: DecisionStripDoc["state"] & { effective_state?: string | null }; tonight_mood?: { mood?: string; effective_mood?: string; large_cap_mood?: string } | null; lanes: (DeskLane & { examples: string[] })[] | null };
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }
interface Ledgers { lanes?: Record<string, LedgerLane> }
interface PosFile { asof?: string; positions?: { symbol?: string; s?: string; trade?: { close?: number }; levels?: { catastrophic?: { level?: number } | null; trading_stop?: number | null }; decision?: { state?: string | null; headline?: string } }[]; guardrails?: { trade_caps?: { today?: { count?: number; cap?: number } } } }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const BLOCKS = [1, 2, 3, 4] as const;

export function TonightV2({ onNav }: { onNav: (tab: string) => void }) {
  const ds = usePeDoc<Strip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json"), ms = usePeDoc<MState>("market_state.json");
  const led = usePeDoc<Ledgers>("lane_ledgers.json"), pos = usePeDoc<PosFile>("positions_copilot.json");
  const { brake, snipes } = useRegimeEngine(); const { P, failed } = usePresence(); const dr = useDecisions(); const pins = usePins(); const F = useFreshness();
  const small = useSmall();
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
      <main className="t2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} />
        <div className="t2-grid">
          <Block n={1} cur={cur} setCur={setCur} q="What does the market say?" side="">
            <Weather ds={ds.doc} mult={snipes?.sizeMultiplier ?? null} brake={brake} />
          </Block>
          <Block n={2} cur={cur} setCur={setCur} q={`What works in ${moodName(ds.doc)} markets?`} side="" open={["lab", "LAB"]} onNav={onNav}>
            <Lanes ds={ds.doc} led={led.doc} onOpen={setOpen} />
          </Block>
          <Block n={3} cur={cur} setCur={setCur} q="Who had big buyers today?" side="" open={["command", "COMMAND"]} onNav={onNav}>
            <Unusual P={P} failed={failed} drm={drMap(dr)} onOpen={setOpen} />
          </Block>
          <Block n={4} cur={cur} setCur={setCur} q="What do I do at the open?" side="" open={["holdings", "HOLDINGS"]} onNav={onNav}>
            <Open ds={ds.doc} P={P} pins={pins} drm={drMap(dr)} pos={pos.doc} posReady={pos.ready} session={session} doneDays={doneDays} onDone={() => session && setDoneDays(markDone(session))} onOpen={setOpen} />
          </Block>
        </div>
        <Drawers ds={ds.doc} P={P} />
      </main>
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
        {open && onNav && <button type="button" className="t2-open" onClick={() => onNav(open[0])}>open {open[1]} →</button>}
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
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="T2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="T2-BAND"><p className="t2-grey">Market read not built tonight · no new buys until it is.</p></section>;
  return (
    <section className="t2-band" data-el="T2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="T2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${ds?.tonight_mood?.effective_mood ? `tonight_mood.effective_mood = ${ds.tonight_mood.effective_mood}` : ""}`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="T2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label="Large-cap mood by session, last 120 sessions, today outlined at the right" /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- block 1: size, breadth, large vs small ---------- */
function Weather({ ds, mult, brake }: { ds: Strip | null; mult: number | null; brake: ReturnType<typeof useRegimeEngine>["brake"] }) {
  const m = mult ?? (brake?.active == null ? null : brake.active ? brake.strikeMultiplier ?? 0.5 : 1);
  const sw = sizeWords(m, brake), stop = sizeStop(m);
  const pct = ds?.state.pct_above_50d ?? null, caps = capBars(ds?.state);
  if (!ds && m == null) return <p className="t2-grey">Weather not read tonight · no new buys until it is.</p>;
  const maxAbs = Math.max(5, ...caps.map((c) => Math.abs(c.pct)));
  return (
    <div className="t2-w">
      <p className="t2-size" data-el="T2-SIZE-WORD"><HoverTerm term="Size guidance" detail={sw.hover}>{sw.face}</HoverTerm></p>
      <svg className="t2-meter" data-el="T2-SIZE" viewBox="0 0 400 34" role="img" aria-label={`Size tonight: ${sw.face}`}>
        <line x1="12" x2="388" y1="12" y2="12" stroke="var(--hair-strong)" strokeWidth="2" />
        {SIZE_STOPS.map((s, i) => <g key={s.word}><line x1={12 + i * 125.3} x2={12 + i * 125.3} y1="6" y2="18" stroke="var(--text)" /><text data-chart-label x={12 + i * 125.3} y="31" textAnchor={i === 0 ? "start" : i === 3 ? "end" : "middle"}>{s.word}</text></g>)}
        {stop != null && <circle cx={12 + stop * 125.3} cy="12" r="7" fill="var(--text)" />}
      </svg>
      <p className="t2-line" data-el="T2-BREADTH-WORD"><HoverTerm term={`Breadth ${pct == null ? "not read" : Math.round(pct)} of 100`} detail={`${breadthSentence(pct)}. 785-name list, share above the 50-day average, today. Weak below 40, mixed 40–60, strong above 60.`}>{pct == null ? "Breadth not read today" : `${Math.round(pct)} of 100 above their 50-day average today: ${breadthWord(pct)}`}</HoverTerm></p>
      {pct != null && (
        <svg className="t2-breadth" data-el="T2-BREADTH" viewBox="0 0 400 34" role="img" aria-label={`${Math.round(pct)} of 100 above the 50-day average today: ${breadthWord(pct)}`}>
          <rect x="12" y="7" width="376" height="10" fill="var(--sunken)" /><rect x={12 + 0.6 * 376} y="7" width={0.4 * 376} height="10" fill="var(--hair)" />
          {[0, 40, 60, 100].map((v) => <g key={v}><line x1={12 + v * 3.76} x2={12 + v * 3.76} y1="3" y2="21" stroke="var(--text)" /><text data-chart-label x={12 + v * 3.76} y="32" textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text></g>)}
          <circle cx={12 + Math.max(0, Math.min(100, pct)) * 3.76} cy="12" r="7" fill="var(--text)" />
        </svg>
      )}
      {caps.length > 0 && (
        <div className="t2-caps" data-el="T2-CAPS" title="decision_strip.json state.nifty_1m_pct (Nifty 50) and state.smallcap_1m_pct (Smallcap 250), last month">
          <svg viewBox="0 0 400 50" role="img" aria-label={caps.map((c) => `${c.label} ${c.pct.toFixed(1)} percent over the last month`).join(", ")}>
            <line x1="230" x2="230" y1="0" y2="46" stroke="var(--text)" />
            {caps.map((c, i) => {
              const w = (Math.abs(c.pct) / maxAbs) * 120, y = 4 + i * 23;
              return <g key={c.key}>
                <text data-chart-label x="0" y={y + 12}>{c.label}</text>
                <rect x={c.pct >= 0 ? 230 : 230 - w} y={y} width={w} height="15" className={c.pct >= 0 ? "t2-up" : "t2-down"} />
                <text data-chart-label x={c.pct >= 0 ? 234 + w : 226 - w} y={y + 12} textAnchor={c.pct >= 0 ? "start" : "end"}>{c.pct >= 0 ? "+" : "−"}{Math.abs(c.pct).toFixed(1)}%</text>
              </g>;
            })}
          </svg>
          <p className="t2-cap-w" data-chart-label>Nifty 50 vs Smallcap 250 · last month</p>
        </div>
      )}
    </div>
  );
}

/* ---------- block 2: what works in this mood ---------- */
function Lanes({ ds, led, onOpen }: { ds: Strip | null; led: Ledgers | null; onOpen: (s: string) => void }) {
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const mood = eff ? MOOD_OF_STATE[eff] ?? null : null;
  if (!ds || !ds.lanes?.length || !mood) return <p className="t2-grey" data-el="T2-LANES">No study by mood yet · built when the nightly conditions setups by state.</p>;
  const { proof, thin } = lanesV2(ds.lanes, mood, led?.lanes);
  const asof = proof[0]?.asof ?? thin.find((x) => x.asof)?.asof ?? null;
  const since = [...proof, ...thin].map((x) => x.paper?.since).filter(Boolean).sort()[0] ?? null;
  return (
    <div className="t2-lanes" data-el="T2-LANES">
      <p className="t2-list-h" data-rank-header><span title={`State: ${STATE_WORD[eff!] ?? eff} (decision_strip.json state.effective_state)`}>in this state</span> · studies to {short(asof)} · paper since {short(since)} · ranked by proof</p>
      <div className="t2-lgrid t2-lgrid-h" aria-hidden="true" data-chart-label><span /><span className="t2-axis"><span>worse than random</span><span>better</span></span><span>paper entries</span><span>names tonight</span></div>
      {proof.map((r) => <LaneRowV2 key={r.id} r={r} onOpen={onOpen} />)}
      {thin.length > 0 && <p className="t2-thin-h">Not enough proof yet in {mood} markets <span>(fewer than 20 cases)</span></p>}
      {thin.map((r) => <LaneRowV2 key={r.id} r={r} onOpen={onOpen} thin />)}
      <p className="t2-legend" data-chart-label><span className="t2-key-bar" /> gain over random picks, 1 month, likely range <span className="t2-dot open" /> open <span className="t2-dot void" /> could not score <span className="t2-dot won" /> won <span className="t2-dot lost" /> lost · 20 dots = all entries</p>
    </div>
  );
}
const short = (d: string | null | undefined): string => {
  if (!d) return "not read";
  const t = new Date(`${d}T00:00:00Z`);
  return Number.isNaN(t.getTime()) ? d : `${t.getUTCDate()} ${t.toLocaleString("en-GB", { month: "short", timeZone: "UTC" })}`;
};
function LaneRowV2({ r, onOpen, thin }: { r: LaneV2; onOpen: (s: string) => void; thin?: boolean }) {
  const zero = liftX(0);
  return (
    <div className={`t2-lgrid t2-lane${thin ? " is-thin" : ""}`} data-lane={r.id} data-n={r.n ?? ""} title={r.hover}>
      <span className="t2-lname">
        <span className="t2-ln">{r.name}</span>
        {!thin && <span className={`t2-verdict${r.works ? " is-works" : ""}`}>{r.verdict}</span>}
      </span>
      <span className="t2-ltrack">
        {r.proof && r.mean != null ? (
          <svg viewBox="0 0 100 14" preserveAspectRatio="none" className="t2-lift" aria-label={`${r.verdict}: ${r.mean >= 0 ? "+" : ""}${r.mean} normal days over random, ${r.n} cases`}>
            <line x1={zero} x2={zero} y1="0" y2="14" stroke="var(--text)" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
            {r.lo != null && r.hi != null && <line x1={liftX(r.lo)} x2={liftX(r.hi)} y1="7" y2="7" stroke="var(--text)" strokeWidth="1.5" vectorEffect="non-scaling-stroke" />}
            <rect x={Math.min(zero, liftX(r.mean))} y="3" width={Math.abs(liftX(r.mean) - zero)} height="8" className={r.works ? "is-works" : "is-ink"} />
          </svg>
        ) : <span className="t2-hatch" aria-label="not enough proof yet" />}
      </span>
      <Paper p={r.paper} />
      <span className="t2-tn">
        <span className="t2-sq" aria-label={`${r.tonight} tonight`}>{Array.from({ length: Math.min(r.tonight, 10) }, (_, i) => <i key={i} />)}{r.tonight > 10 && <b>+</b>}</span>
        <em data-chart-label>{r.tonight}</em>
        <span className="t2-names">{r.names.slice(0, 2).map((s) => <button type="button" key={s} className="t2-sym" onClick={() => onOpen(s)}>{s}</button>)}</span>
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

/* ---------- block 3: who had big buyers ---------- */
function Unusual({ P, failed, drm, onOpen }: { P: Presence | null; failed: boolean; drm: ReturnType<typeof drMap>; onOpen: (s: string) => void }) {
  if (!P) return <p className="t2-grey">{failed ? "Big-buyer scan did not run tonight." : "Big-buyer scan loading."}</p>;
  const rows = unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 6);
  if (!rows.length) return <p className="t2-grey">Quiet day: no stock had unusual buying today.</p>;
  const nAct = unusualRows(P, (s) => drm.get(`PRESENCE:${s}`), false, 99).filter((x) => x.act).length;
  const score = (s: string) => P.rows.find((r) => r.s === s)?.score ?? 0;
  return (
    <div className="t2-un" data-el="T2-UNUSUAL">
      <p className="t2-list-h" data-rank-header>ranked by big-buyer score today <span data-chart-label>· end label = signs on, of 10</span></p>
      <ol className="t2-rank">
        {rows.map((r, i) => (
          <li key={r.sym} className="t2-rrow" data-rank={i + 1} title={`${r.sym}: ${r.reason}${r.risk ? ` · ${r.risk}` : ""} · ${r.call.toLowerCase()} · big-buyer score ${Math.round(score(r.sym) * 100)} of 100\n${r.hover}`}>
            <button type="button" className="t2-sym" data-chart-label onClick={() => onOpen(r.sym)}>{r.sym}</button>
            <span className="t2-rtrack"><i style={{ width: `${Math.max(2, Math.min(100, score(r.sym) * 100)).toFixed(0)}%` }} /></span>
            <span className="t2-rv" data-chart-label>{r.n} of 10</span>
          </li>
        ))}
      </ol>
      <p className="t2-sub3" title={`${unusualCount(P)} names had unusual buying today (presence.json counts)`}>{unusualCount(P)} names today · {nAct === 0 ? "none a buy yet" : `${nAct} ready to buy`}</p>
    </div>
  );
}

/* ---------- block 4: what do I do at the open ---------- */
function Open({ ds, P, pins, drm, pos, posReady, session, doneDays, onDone, onOpen }: {
  ds: Strip | null; P: Presence | null; pins: string[]; drm: ReturnType<typeof drMap>; pos: PosFile | null; posReady: boolean; session: string; doneDays: string[]; onDone: () => void; onOpen: (s: string) => void;
}) {
  const models = pins.map((s) => pinModel(s, P, drm.get(`PRESENCE:${s}`), false));
  const nOrders = models.filter((m) => m.act).length;
  const cap = pos?.guardrails?.trade_caps?.today;
  const held = pos?.positions ?? [];
  const days = session ? lastWeekdays(session, 20) : [];
  const doneToday = !!session && doneDays.includes(session);
  return (
    <div className="t2-open-b">
      <p className="t2-act" data-el="T2-ACTION">{actionLine(ds?.sentence.implication)}</p>
      <p className="t2-orders" data-el="T2-ORDERS" {...(nOrders > 0 ? { "data-act": "1" } : {})}><span title={cap ? `Trades today ${cap.count ?? 0} of ${cap.cap ?? "?"} (daily cap, positions_copilot.json guardrails.trade_caps.today)` : "Trade log not read"}>{nOrders} {nOrders === 1 ? "order" : "orders"} for the open{cap && (cap.count ?? 0) > 0 ? ` · ${cap.count} of ${cap.cap ?? "?"} trades used today` : ""}</span></p>
      <div className="t2-my" data-el="T2-MYLIST">
        <span className="t2-k">My list</span>
        {models.length === 0 ? <span className="t2-grey" title="Press p on any name to pin it (up to 5)">nothing pinned</span> : (
          <ul className="t2-pins">{models.map((m) => (
            <li key={m.sym} title={m.hover}>
              <button type="button" className="t2-sym" onClick={() => onOpen(m.sym)}>{m.sym}</button>
              <TonightRuler w={80} />
              <span className="t2-risk">{m.risk}</span>
              <button type="button" className="t2-unpin" onClick={() => toast(toggleSymbol(m.sym).toast)} aria-label={`Unpin ${m.sym}`}>unpin</button>
            </li>))}
          </ul>
        )}
      </div>
      <div className="t2-my" data-el="T2-HOLD">
        <span className="t2-k">Holdings</span>
        {!posReady ? <span className="t2-grey">loading</span> : !pos ? <span className="t2-grey">holdings file not read tonight</span> : held.length === 0 ? <span className="t2-grey">nothing held on file</span> : (
          <ul className="t2-pins">{held.map((h) => {
            const sym = h.symbol ?? h.s ?? "?", stop = h.levels?.catastrophic?.level ?? h.levels?.trading_stop ?? null, close = h.trade?.close ?? null;
            const gap = stop != null && close ? Math.max(0, ((close - stop) / close) * 100) : null;
            return <li key={sym} title={h.decision?.headline ?? ""}><button type="button" className="t2-sym" onClick={() => onOpen(sym)}>{sym}</button><span className="t2-gap"><i style={{ width: `${Math.min(100, (gap ?? 0) * 5)}%` }} /></span><span className="t2-risk">{gap == null ? "no stop on file" : `stop ${gap.toFixed(0)}% below today`}</span></li>;
          })}</ul>
        )}
      </div>
      <div className="t2-done" data-el="T2-DONE">
        <span className="t2-dstrip" aria-label="Finished evenings, last 20 weekdays">{days.map((x) => <i key={x} className={doneDays.includes(x) ? "is-on" : ""} title={x} />)}</span>
        <span className="t2-cap" data-chart-label>finished evenings · last 20 weekdays</span>
        <button type="button" className="t2-donebtn" onClick={onDone} disabled={!session || doneToday}>{doneToday ? "Done ✓" : "Mark done"}</button>
      </div>
    </div>
  );
}

/* ---------- drawers: the depth, closed ---------- */
function Drawers({ ds, P }: { ds: Strip | null; P: Presence | null }) {
  const s = ds?.sentence, lanes = ds?.lanes ?? [];
  return (
    <div className="t2-drawers" data-el="T2-DRAWERS">
      <p className="coherence-explainer t2-explain" data-explains="tonight">{TONIGHT_V2_EXPLAIN}</p>
      <div className="t2-drow">
        <details className="t2-drawer"><summary>Why this state</summary>
          <div className="t2-dbody">
            <p>{s?.header ?? "Market read unavailable tonight."}</p><p>{s?.numbers ?? "Numbers not read."}</p><p>{s?.implication ?? "No implication until the market read is complete."}</p>
            <ul>{lanes.map((l) => <li key={l.id}><b>{l.label}</b> · {laneEvidence(l as never)}</li>)}</ul>
            <p>{ds?.forward_paper?.text ?? "Forward paper not read."}</p>
            {Object.keys(ds?.missing ?? {}).length > 0 && <p>{JSON.stringify(ds?.missing)}</p>}
            <a href="#market">Open the full market picture ▸</a>
          </div>
        </details>
        <details className="t2-drawer"><summary>Engine tonight</summary><div className="t2-dbody"><p>setups fired tonight · being tested</p><TonightTeacherSummary /></div></details>
        <details className="t2-drawer"><summary>Read all values</summary>
          <div className="t2-dbody">
            <ul>{lanes.map((l) => <li key={l.id}><b>{l.label}</b>{(["sunny", "bumpy", "stormy"] as const).map((m) => <div key={m}>{m}: {l.by_mood?.[m]?.word ?? "—"} · {l.by_mood?.[m]?.number ?? "no row"}</div>)}</li>)}</ul>
            {P && <><p>{hindFace(P.hindcast)}</p><p>{moreLine(P, 6)}</p></>}
            <p>F&amp;O ban list: not tracked yet (design/data/feeds/fo_ban.jsonl is not served to the app).</p>
          </div>
        </details>
        <span className="t2-keys" data-chart-label title="p pins the name under the cursor · n / N next or previous block · ? shows every key">keys: p · n · ?</span>
      </div>
    </div>
  );
}
