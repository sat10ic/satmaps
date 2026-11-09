/* HOLDINGS v2 (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_HOLDINGS_2026-11.md.
   One question: what do I do with what I hold at the open: hold, trim or exit?
   Band (state ribbon + two-tier mood), then 1 the hero (one track per holding on a shared R scale, verdict word on top), 2 account room, 3 the exit rule in this mood.
   No black bars, no pills, no tables. Blue only on ACT (theme/act.css [data-act="1"] .h2-copy): a Copy order button whose decision asks for a quantity.
   The v1 holdings step stays whole inside the v1 routine in LAB › Retired (views/tonight/RetiredTonightViews.tsx). */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Masthead } from "@/components/nav/MastNav";
import { HonestyLine } from "@/components/foundation/HonestyLine";
import { StateRibbon } from "@/components/StateRibbon";
import { HoverTerm } from "@/components/HoverTerm";
import { StockOverlay } from "@/components/foundation/StockOverlay";
import { toast } from "@/components/foundation/GlobalKeys";
import { usePeDoc } from "@/components/pe/PeEngine";
import { ExitPlanLineLive, SizingCellView } from "@/components/pe/PeLinks";
import { useFreshness, fmtDay } from "@/components/freshness/Freshness";
import { useStructure, exitSuffix } from "@/lib/chips";
import { moodWord, PHASE_WORDS } from "@/lib/plain";
import { EXIT_TRAIL_WORDS, EXIT_CLOSE_WORDS } from "@/lib/polyEngine";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, STATE_WORD, type CalSession, type Mood } from "@/lib/deskData";
import {
  damageWords, fracWord, heroSentence, legOf, limitBars, orderText, policyOf, roomWord, scaleOf, sortPositions, sourcesOf, symOf, trackOf, verdictOf,
  type Leg, type PosFile, type Position, type Track,
} from "./holdingsV2";
import "../tonight/tonight-v2.css"; /* house style (read-only reuse of the .t2-* band, block and drawer rules) */
import "./holdings-v2.css";

interface Strip { session?: string; state: { router?: string | null; effective_state?: string | null; small_mid_state?: string | null; phase?: string | null }; tonight_mood?: { mood?: string } | null }
interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }
interface Alerts { events?: unknown[] }

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
const EXPLAIN = "R = your risk per share (buy price minus stop) · first sale = the exit rule's first partial sell · open risk = what you lose if every stop hits";

export function HoldingsV2({ onNav }: { onNav: (tab: string) => void }) {
  const ds = usePeDoc<Strip>("decision_strip.json"), cal = usePeDoc<MoodCal>("mood_calendar.json"), ms = usePeDoc<MState>("market_state.json");
  const pos = usePeDoc<PosFile>("positions_copilot.json"), vx = usePeDoc<unknown>("exit_versions.json"), pa = usePeDoc<Alerts>("position_alerts.json");
  const F = useFreshness(); const small = useSmall();
  const [open, setOpen] = useState<string | null>(null);
  const held = useMemo(() => sortPositions(pos.doc?.positions ?? []), [pos.doc]);
  const stale = !!F && !!pos.doc?.asof && pos.doc.asof < F.expected;
  /* the exit leg the copilot reads: the position's own exit_policy (router state, version), else tonight's router state */
  const p0 = held.map(policyOf).find((x) => x?.router_state) ?? null;
  const legState = p0?.router_state ?? ds.doc?.state.router ?? null, legVersion = p0?.version ?? "poly_default";
  return (
    <div className="satmaps-app t2-root h2-root" data-screen="holdings-v2">
      <div className="sm-root"><Masthead current="holdings" onNav={onNav} /></div>
      <HonestyLine screen="holdings" el="H-HON" what="what I hold" doText="hold, trim or exit at the open" files={["positions_copilot.json", "exit_versions.json", "decision_strip.json"]} primary="positions_copilot.json" />
      <main className="t2 h2">
        <Band ds={ds.doc} cal={cal.doc} ms={ms.doc} small={small} ready={ds.ready && cal.ready && ms.ready} />
        <div className="h2-grid">
          <Block n={1} q="Hold, trim or exit at the open?" el="H2-B1" wide>
            <Hero f={pos.doc} ready={pos.ready} held={held} stale={stale} expected={F?.expected ?? null} vx={vx.doc} small={small} onOpen={setOpen} />
            <After f={pos.doc} alerts={pa.doc} />
          </Block>
          <div className="h2-col">
            <Block n={2} q="How much room is left?" el="H2-B2"><Room f={pos.doc} ready={pos.ready} /></Block>
            <Block n={3} q="When do I leave in this mood?" el="H2-B3"><ExitRule vx={vx.doc} ready={vx.ready} state={legState} version={legVersion} /></Block>
          </div>
        </div>
        <Drawers f={pos.doc} held={held} onNav={onNav} />
      </main>
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>
  );
}

function Block({ n, q, el, wide, children }: { n: number; q: string; el: string; wide?: boolean; children: ReactNode }) {
  return (
    <section className={`t2-block h2-block${wide ? " is-wide" : ""}`} data-el={el} data-step={n} aria-label={q}>
      <header className="t2-bh"><h2><span className="t2-num">{n}</span>{q}</h2></header>
      {children}
    </section>
  );
}

/* ---------- band: same two-tier headline and ribbon as TONIGHT v2 ---------- */
function Band({ ds, cal, ms, small, ready }: { ds: Strip | null; cal: MoodCal | null; ms: MState | null; small: boolean; ready: boolean }) {
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? ds?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, small ? 40 : 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, small, ds, router, phase]);
  if (!ready) return <section className="t2-band" data-el="H2-BAND"><p className="t2-grey">Market read loading.</p></section>;
  if (!ds && !ms) return <section className="t2-band" data-el="H2-BAND"><p className="t2-grey">Market read not built tonight.</p></section>;
  return (
    <section className="t2-band" data-el="H2-BAND">
      <div className="t2-head">
        <p className="t2-h1" data-el="H2-HEAD-SMALL"><HoverTerm term={`Effective state ${eff ?? "not read"}`} detail={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}.`}>{tierHeadline(eff, "small")}</HoverTerm></p>
        <p className="t2-h2" data-el="H2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
      </div>
      <div className="t2-rib">
        {cells.length > 1 ? <StateRibbon cells={cells} label="Large-cap mood by session, last 120 sessions, today outlined at the right" /> : <p className="t2-grey">Mood history not built yet.</p>}
        <p className="t2-cap" data-chart-label><span><i className="sw m-sunny" />sunny</span><span><i className="sw m-bumpy" />bumpy</span><span><i className="sw m-stormy" />stormy</span><span>large-cap mood · last {cells.length} sessions · today outlined</span></p>
      </div>
    </section>
  );
}

/* ---------- block 1: the hero ---------- */
function Hero({ f, ready, held, stale, expected, vx, small, onOpen }: { f: PosFile | null; ready: boolean; held: Position[]; stale: boolean; expected: string | null; vx: unknown; small: boolean; onOpen: (s: string) => void }) {
  if (!ready) return <p className="t2-grey">Holdings loading.</p>;
  if (!f) return <p className="t2-grey" data-el="H2-HERO">Holdings file not read tonight · positions_copilot.json is missing.</p>;
  const tracks = held.map((p) => trackOf(p, legOf(vx, policyOf(p)?.version, policyOf(p)?.router_state)));
  const sc = scaleOf(tracks);
  return (
    <div className="h2-hero">
      <p className="h2-hsent" data-el="H2-HERO">{heroSentence(held)}</p>
      {stale && <p className="t2-grey" data-el="H2-STALE">Holdings as of {fmtDay(f.asof)}; the latest close is {fmtDay(expected)}.</p>}
      <p className="t2-list-h" data-rank-header>held now · as of {fmtDay(f.asof)} · sorted exit, trim, hold · all states (no per-mood data yet)</p>
      {held.length === 0 ? <Empty f={f} small={small} /> : (
        <ol className="h2-tiles" data-el="H2-TILES">
          {held.map((p, i) => <Tile key={symOf(p)} p={p} t={tracks[i]!} sc={sc} stale={stale} w={small ? 350 : 420} onOpen={onOpen} />)}
        </ol>
      )}
    </div>
  );
}

function Tile({ p, t, sc, stale, w, onOpen }: { p: Position; t: Track; sc: [number, number]; stale: boolean; w: number; onOpen: (s: string) => void }) {
  const KST = useStructure();
  const sym = symOf(p), v = verdictOf(p.decision?.state, p.decision?.action), ord = orderText(p), pol = policyOf(p);
  const hover = [p.decision?.headline, pol?.primary, damageWords(p.damage?.label) + exitSuffix(KST, sym)].filter(Boolean).join("\n");
  const act = !!ord && !stale;
  const copy = async () => { try { await navigator.clipboard?.writeText(ord!); toast(`Copied: ${ord}`); } catch { toast(`Copy failed. Order: ${ord}`); } };
  return (
    <li className={`h2-tile is-${v.kind}`} data-pos={sym} data-kind={v.kind} title={hover}>
      <div className="h2-th">
        <span className={`h2-verdict is-${v.kind}`}>{v.word}</span>
        <button type="button" className="t2-sym" onClick={() => onOpen(sym)}>{sym}</button>
        {ord && <span className="h2-copyw" {...(act ? { "data-act": "1" } : {})}><button type="button" className="h2-copy" onClick={() => void copy()} title={`${ord} (copies the order text; SatMaps never places orders)`}>Copy order</button></span>}
      </div>
      <TrackSvg t={t} sc={sc} kind={v.kind} w={w} />
      <p className="h2-tl">{damageWords(p.damage?.label)}{p.trade?.days_held != null ? ` · day ${p.trade.days_held}` : ""}</p>
    </li>
  );
}

/* w = the pixel width the track is drawn for (tile, key or phone), so 12 px labels stay 12 px; labels that would overlap are dropped (the hover keeps them) */
function TrackSvg({ t, sc, kind, w, example = false }: { t: Track; sc: [number, number]; kind: string; w: number; example?: boolean }) {
  const W = w, [lo, hi] = sc, X = (r: number) => 12 + ((Math.max(lo, Math.min(hi, r)) - lo) / (hi - lo)) * (W - 24);
  const y = 22, lbl: { x: number; s: string; cls?: string }[] = [];
  const half = (s: string) => s.length * 3.7 + 4, edge = (x: number, s: string) => Math.max(half(s), Math.min(W - half(s), x));
  const push = (x0: number, s: string, cls?: string) => { const x = edge(x0, s); if (lbl.every((l) => (l.cls === "is-now") !== (cls === "is-now") || Math.abs(l.x - x) > half(l.s) + half(s))) lbl.push({ x, s, cls }); };
  if (t.now != null) push(X(t.now), example ? "today" : `today ${t.now >= 0 ? "+" : "−"}${Math.abs(t.now).toFixed(1)}R`, "is-now");
  if (t.stop != null) push(X(t.stop), example ? "your stop" : t.stopPctBelow == null ? "your stop" : t.stopPctBelow >= 0 ? `stop ${t.stopPctBelow}% below` : `${Math.abs(t.stopPctBelow)}% under stop`);
  push(X(0), "your buy");
  if (t.first != null) push(X(t.first), "first sale");
  if (t.be != null) push(X(t.be), "stop to buy");
  if (t.best != null) push(X(t.best), "best so far");
  if (t.cat != null) push(X(t.cat), "hard stop");
  const tri = (x: number) => `M${x - 6},${y - 7} L${x + 6},${y} L${x - 6},${y + 7} Z`;
  return (
    <svg className={`h2-track${example ? " is-example" : ""}`} viewBox={`0 0 ${W} 46`} style={{ maxWidth: W }} role="img" data-example={example ? "1" : undefined}
      aria-label={example ? "Example layout, not a holding: hard stop, your stop, your buy, today, best so far, first sale on one line" : `${t.sym}: price ${t.now == null ? "not measured" : `${t.now.toFixed(1)} R from your buy`}, stop ${t.stopPctBelow ?? "?"}% below`}>
      {t.cat != null && t.stop != null && <rect x={X(t.cat)} y={y - 5} width={Math.max(0, X(t.stop) - X(t.cat))} height="10" className="h2-danger" />}
      <line x1="10" x2={W - 10} y1={y} y2={y} className="h2-axis" />
      {t.now != null && <line x1={X(0)} x2={X(t.now)} y1={y} y2={y} className={`h2-run is-${kind}`} />}
      {t.cat != null && <rect x={X(t.cat) - 5} y={y - 5} width="10" height="10" className="h2-cat" />}
      {t.stop != null && <rect x={X(t.stop) - 5} y={y - 5} width="10" height="10" className="h2-stop" />}
      <path d={`M${X(0)},${y - 7} L${X(0) + 7},${y} L${X(0)},${y + 7} L${X(0) - 7},${y} Z`} className="h2-buy" />
      {t.be != null && <line x1={X(t.be)} x2={X(t.be)} y1={y - 9} y2={y + 9} className="h2-be" />}
      {t.first != null && <path d={tri(X(t.first))} className="h2-first" />}
      {t.best != null && <path d={`M${X(t.best) - 6},${y - 3} L${X(t.best)},${y - 11} L${X(t.best) + 6},${y - 3}`} className="h2-best" />}
      {t.now != null && <circle cx={X(t.now)} cy={y} r="7" className={`h2-now is-${kind}`} />}
      {lbl.map((l) => <text key={l.s} data-chart-label x={l.x} y={l.cls === "is-now" ? 8 : 44} textAnchor="middle" className={l.cls}>{l.s}</text>)}
    </svg>
  );
}

/* the empty state: a key (no symbol, no numbers) and the three ways to add holdings */
const KEY: Track = { sym: "example", cat: -2, stop: -1, now: 0.6, best: 1.6, first: 2.4, be: null, stopPctBelow: null };
function Empty({ f, small }: { f: PosFile; small: boolean }) {
  const src = sourcesOf(f);
  return (
    <div className="h2-empty">
      <div className="h2-key" data-el="H2-GHOST">
        <TrackSvg t={KEY} sc={[-2.4, 2.9]} kind="hold" w={small ? 330 : 620} example />
        <p className="h2-keycap" data-chart-label>each holding draws one track like this · stop on the left, first sale on the right</p>
      </div>
      <div className="h2-add" data-el="H2-ADD">
        <p className="h2-addh">Add holdings</p>
        <ul>{src.map((s) => (
          <li key={s.id} data-source={s.id} title={s.hover}>
            <i className={`h2-sdot${s.on ? " is-on" : ""}`} aria-hidden="true" />
            <span className="h2-sn">{s.name}</span><span className="h2-sw" data-chart-label>{s.where}</span><span className="h2-ss" data-chart-label>{s.status}</span>
          </li>))}
        </ul>
      </div>
    </div>
  );
}

/* line under the hero: what else needs a look after the open */
function After({ f, alerts }: { f: PosFile | null; alerts: Alerts | null }) {
  if (!f) return null;
  const items: [string, number][] = [["sold, on re-entry watch", f.exitedWatch?.length ?? 0], ["alerts", (f.alerts?.length ?? 0) + (alerts?.events?.length ?? 0)], ["cooldowns", f.guardrails?.cooldown?.active?.length ?? 0], ["without a stop", f.guardrails?.no_stop?.length ?? 0]];
  const any = items.some(([, n]) => n > 0);
  if (!any) return <p className="t2-grey h2-after" data-el="H2-AFTER" title="positions_copilot.json exitedWatch, alerts, guardrails.cooldown.active, guardrails.no_stop; position_alerts.json events">After the open: nothing sold on watch, no alerts, no cooldowns · as of {fmtDay(f.asof)}</p>;
  return <p className="h2-after" data-el="H2-AFTER">{items.filter(([, n]) => n > 0).map(([k, n]) => <span key={k} className="h2-aft"><span className="t2-sq">{Array.from({ length: Math.min(n, 10) }, (_, i) => <i key={i} />)}</span> {n} {k}</span>)}</p>;
}

/* ---------- block 2: account room ---------- */
function Room({ f, ready }: { f: PosFile | null; ready: boolean }) {
  if (!ready) return <p className="t2-grey">Account limits loading.</p>;
  const l = f?.limits, cap = l?.capacity, tc = f?.guardrails?.trade_caps;
  if (!l) return <p className="t2-grey" data-el="H2-LIMITS">Account limits not built tonight.</p>;
  const bars = limitBars(l), maxLim = Math.max(...bars.map((b) => Math.abs(b.limit)), 1);
  const heat = cap?.open_risk_pct ?? null, heatCap = cap?.heat_limit_pct ?? null;
  const sq = (n: number, on: number, cls: string) => Array.from({ length: n }, (_, i) => <i key={i} className={i < on ? `is-on ${cls}` : cls} />);
  return (
    <div className="h2-room">
      <p className="h2-rw" title={`positions_copilot.json limits.state = ${l.state}; ${l.reason ?? ""} Profile ${l.profile ?? "?"}, capital Rs ${l.capital?.toLocaleString("en-IN") ?? "?"}. ${l.status ?? ""}`}>{roomWord(l)}</p>
      <p className="t2-list-h" data-rank-header>loss vs each limit · sorted by window · all states (no per-mood data yet)</p>
      <svg className="h2-limits" data-el="H2-LIMITS" viewBox={`0 0 400 ${bars.length * 20 + 2}`} role="img" aria-label={bars.map((b) => `${b.label}: ${b.pct}% of a ${b.limit}% limit`).join("; ")}>
        {bars.map((b, i) => {
          const w = (Math.abs(b.limit) / maxLim) * 250, fill = b.pct < 0 ? Math.min(1, Math.abs(b.pct) / Math.abs(b.limit)) * w : 0, y = 2 + i * 20;
          return <g key={b.key}>
            <text data-chart-label x="0" y={y + 11}>{b.label}</text>
            <rect x="96" y={y + 2} width={w} height="10" className="h2-ltrack" />
            <rect x="96" y={y + 2} width={fill} height="10" className={b.hit ? "h2-lhit" : "h2-lfill"} />
            <line x1={96 + w} x2={96 + w} y1={y} y2={y + 14} className="h2-lcap" />
            <text data-chart-label x={102 + w} y={y + 11}>{b.pct < 0 ? `${b.pct}% of ` : ""}{b.limit}%</text>
          </g>;
        })}
      </svg>
      {heat != null && heatCap != null && (
        <div className="h2-row" data-el="H2-HEAT" title={`limits.capacity.open_risk_pct ${heat}% (Rs ${cap?.open_risk_rs ?? 0}) vs heat_limit_pct ${heatCap}%. Risk per trade ${cap?.risk_per_trade_pct ?? "?"}% (Rs ${cap?.risk_per_trade_rs ?? "?"}).`}>
          <span className="h2-k" data-chart-label>open risk</span>
          <span className="h2-hbar"><i style={{ width: `${Math.min(100, (heat / heatCap) * 100)}%` }} /></span>
          <span className="h2-v" data-chart-label>{heat}% of {heatCap}% cap</span>
        </div>
      )}
      {cap?.max_positions != null && (
        <div className="h2-row" data-el="H2-SLOTS" title={`limits.capacity: ${cap.open_positions ?? 0} open, ${cap.slots_free ?? "?"} free, max ${cap.max_positions}`}>
          <span className="h2-k" data-chart-label>slots</span>
          <span className="h2-sqs">{sq(cap.max_positions, cap.open_positions ?? 0, "big")}</span>
          <span className="h2-v" data-chart-label>{cap.open_positions ?? 0} of {cap.max_positions} used</span>
        </div>
      )}
      {tc?.today && (
        <div className="h2-row" data-el="H2-ENTRIES" title={`guardrails.trade_caps: today ${tc.today.count ?? 0} of ${tc.today.cap ?? "?"}, week ${tc.week?.count ?? 0} of ${tc.week?.cap ?? "?"}; ${tc.entries_left_next_session ?? "?"} entries left on ${tc.next_session ?? "?"}`}>
          <span className="h2-k" data-chart-label>entries</span>
          <span className="h2-sqs">{sq(tc.today.cap ?? 0, tc.today.count ?? 0, "")}<b /> {sq(tc.week?.cap ?? 0, tc.week?.count ?? 0, "sm")}</span>
          <span className="h2-v" data-chart-label>{tc.today.count ?? 0} of {tc.today.cap} today · {tc.week?.count ?? 0} of {tc.week?.cap} this week</span>
        </div>
      )}
    </div>
  );
}

/* ---------- block 3: the exit rule in this mood ---------- */
function ExitRule({ vx, ready, state, version }: { vx: unknown; ready: boolean; state: string | null; version: string }) {
  const [all, setAll] = useState(false);
  if (!ready) return <p className="t2-grey">Exit rule loading.</p>;
  const leg = legOf(vx, version, state);
  if (!vx || !leg) return <p className="t2-grey" data-el="H2-EXIT">Exit rule not read · exit_versions.json {vx ? `has no ${version} leg for ${state ?? "this state"}` : "is missing"}.</p>;
  const other = legOf(vx, version, state === "CHOPPY" ? "EXPANDING" : "CHOPPY");
  return (
    <div className="h2-exit" data-el="H2-EXIT">
      <p className="t2-list-h" data-el="H2-EXIT-H">
        <span title={`The copilot's exit leg reads the large-cap (router) state: ${state}. Version ${version}: ${leg.label ?? ""}`}>in this state</span> · large caps {MOOD_OF_STATE[state ?? ""] ?? "?"}, the mood the exit rule reads ·{" "}
        <button type="button" className="h2-all" aria-pressed={all} onClick={() => setAll((x) => !x)}>{all ? "this state only" : "all states"}</button>
      </p>
      <Ruler leg={leg} />
      {all && other && <Ruler leg={other} />}
    </div>
  );
}
function Ruler({ leg }: { leg: Leg }) {
  const lo = -1.5, hi = 3.5, X = (r: number) => 12 + ((r - lo) / (hi - lo)) * 376, y = 28;
  const firstX = leg.firstR != null ? X(leg.firstR) : null, beX = leg.beR != null ? X(leg.beR) : null;
  const trailFrom = Math.max(firstX ?? 0, beX ?? 0, X(0.5));
  const mood = MOOD_OF_STATE[leg.state] ?? leg.state.toLowerCase();
  const tip = `exit_versions.json ${leg.state}: first sale ${leg.firstWord ?? "none"} (${fracWord(leg.frac)}), stop to your buy ${leg.beAfterFirst ? "after the first sale" : leg.beR != null ? `at +${leg.beR}R` : "never"}, trail ${EXIT_TRAIL_WORDS[leg.trail ?? ""] ?? leg.trail ?? "?"}, exit on ${EXIT_CLOSE_WORDS[leg.close ?? ""] ?? leg.close ?? "?"}, extension trims: ${leg.trims.join(", ") || "none"}.`;
  return (
    <figure className="h2-ruler" data-leg={leg.state} title={tip}>
      <svg viewBox="0 0 400 66" role="img" aria-label={`Exit rule when large caps are ${mood}: ${tip}`}>
        <text data-chart-label x="12" y="10" className="h2-rmood">{mood} ({STATE_WORD[leg.state] ?? leg.state.toLowerCase()})</text>
        <rect x={trailFrom} y={y - 5} width={388 - trailFrom} height="10" className="h2-trail" />
        <line x1="12" x2="388" y1={y} y2={y} className="h2-axis" />
        {[-1, 0, 1, 2, 3].map((r) => <g key={r}><line x1={X(r)} x2={X(r)} y1={y + 6} y2={y + 10} className="h2-axis" /><text data-chart-label x={X(r)} y={y + 21} textAnchor="middle">{r === 0 ? "0" : `${r > 0 ? "+" : "−"}${Math.abs(r)}R`}</text></g>)}
        <rect x={X(-1) - 5} y={y - 5} width="10" height="10" className="h2-stop" />
        <path d={`M${X(0)},${y - 7} L${X(0) + 7},${y} L${X(0)},${y + 7} L${X(0) - 7},${y} Z`} className="h2-buy" />
        {firstX != null && <path d={`M${firstX - 6},${y - 7} L${firstX + 6},${y} L${firstX - 6},${y + 7} Z`} className="h2-first" />}
        {beX != null && <line x1={beX} x2={beX} y1={y - 9} y2={y + 9} className="h2-be" />}
        <text data-chart-label x="12" y={y + 34} textAnchor="start">stop: sell all</text>
        {firstX != null && <text data-chart-label x={firstX} y="10" textAnchor="middle">sell {fracWord(leg.frac)}{leg.beAfterFirst ? ", stop to buy" : ""}</text>}
        {beX != null && <text data-chart-label x={beX} y="10" textAnchor="middle">stop to buy</text>}
        <text data-chart-label x="388" y={y + 34} textAnchor="end">trail the rest</text>
      </svg>
    </figure>
  );
}

/* ---------- drawers ---------- */
function Drawers({ f, held, onNav }: { f: PosFile | null; held: Position[]; onNav: (t: string) => void }) {
  const l = f?.limits, cap = l?.capacity, tc = f?.guardrails?.trade_caps;
  return (
    <div className="t2-drawers" data-el="H2-DRAWERS">
      <p className="coherence-explainer t2-explain" data-explains="holdings">{EXPLAIN}</p>
      <div className="t2-drow">
        <details className="t2-drawer" data-el="H2-HOW"><summary>How to add holdings</summary>
          <div className="t2-dbody">
            <p>{f?.summary?.message ?? "positions_copilot.json not read."}</p>
            <ul>
              <li>Typed file: {f?.sources?.manual?.status ?? "?"} · {f?.sources?.manual?.message ?? "not read"}</li>
              <li>Dhan: {f?.sources?.dhan?.status ?? "?"} · {f?.sources?.dhan?.message ?? "not read"}</li>
              <li>Fields per holding: symbol, qty, avg_price, entry_date, planned_stop (your stop), setup (optional). The nightly copilot then draws the track and the verdict.</li>
            </ul>
            <p>SatMaps never places orders; Copy order copies the text for you to place it yourself.</p>
          </div>
        </details>
        <details className="t2-drawer" data-el="H2-ALL"><summary>Read all values</summary>
          <div className="t2-dbody">
            {held.length === 0 && <p>No holdings on file ({f?.status ?? "status not read"}).</p>}
            {held.map((p) => <HoldValues key={symOf(p)} p={p} />)}
            {l && <p>Account: capital Rs {l.capital?.toLocaleString("en-IN") ?? "?"} · profile {l.profile ?? "?"} · limits {l.state ?? "?"} ({l.reason ?? ""}) · risk per trade {cap?.risk_per_trade_pct ?? "?"}% (Rs {cap?.risk_per_trade_rs ?? "?"}) · open risk Rs {cap?.open_risk_rs ?? 0} · {l.status ?? ""}</p>}
            {tc && <p>Entries left on {fmtDay(tc.next_session)}: {tc.entries_left_next_session ?? "?"} · cooldown after a loss: {f?.guardrails?.cooldown?.cooldown_sessions ?? "?"} sessions · exit nags {f?.guardrails?.exit_nags?.length ?? 0} · nags {f?.guardrails?.nags?.length ?? 0}</p>}
            {f?.market?.regime?.label && <p>Copilot market read: {f.market.regime.label}</p>}
            <p>F&amp;O ban list: not tracked yet (design/data/feeds/fo_ban.jsonl is not served to the app).</p>
            <p><button type="button" className="t2-open" onClick={() => onNav("lab")}>The v1 holdings step lives in LAB › Retired (TONIGHT v1 routine, step 4) →</button></p>
          </div>
        </details>
        <span className="t2-keys" data-chart-label title="p pins the name under the cursor · Enter opens · ? shows every key">keys: p · ?</span>
      </div>
    </div>
  );
}
function HoldValues({ p }: { p: Position }) {
  const KST = useStructure();
  const sym = symOf(p), pol = policyOf(p), v = verdictOf(p.decision?.state, p.decision?.action);
  return (
    <div className="h2-hv" data-values={sym}>
      <p><b>{sym}</b> · {v.word} · {damageWords(p.damage?.label)}{exitSuffix(KST, sym)} · {p.decision?.headline ?? "no headline"}</p>
      <ul>{(p.decision?.reasons ?? []).map((r, i) => <li key={i}>{r.text}</li>)}</ul>
      <p><ExitPlanLineLive plain state={pol?.router_state ?? null} version={pol?.version ?? null} /></p>
      <p>{pol?.primary ? <HoverTerm term={pol.primary} detail={pol.hover}>{pol.primary.replace(/([+−-]?[\d.]+)R\b/g, "$1 times the entry risk").replace(/router/gi, "market mood").replace(/legacy rule/gi, "older rule")}</HoverTerm> : "Exit plan not built yet (exit_policy missing in positions_copilot.json)."}</p>
      <p>{p.size != null ? <SizingCellView size={p.size} plain /> : "Sizing not built yet (no size field in positions_copilot.json)."}</p>
      {p.entry_state && pol?.router_state && p.entry_state !== pol.router_state && <p>Bought when the market was {moodWord(p.entry_state).replace(/^Trend: /, "").split(",")[0]}; now it is {moodWord(pol.router_state).replace(/^Trend: /, "").split(",")[0]}.</p>}
      {p.decision?.hold_through && <p>Hard stop {p.decision.hold_through.catastrophic_stop} · {p.decision.hold_through.expiry_rule}</p>}
    </div>
  );
}
