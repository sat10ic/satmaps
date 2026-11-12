/* HOLDINGS v2 (overhaul v2 grammar pass, 9 Nov 2026). Brief: design/ux_overhaul/briefs/V2_HOLDINGS_2026-11.md.
   One question: what do I do with what I hold at the open: hold, trim or exit?
   Band (state ribbon + two-tier mood), then 1 the hero (one track per holding on a shared R scale, verdict word on top), 2 account room, 3 the exit rule in this mood.
   No black bars, no pills, no tables. Blue only on ACT (theme/act.css [data-act="1"] .h2-copy): a Copy order button whose decision asks for a quantity.
   The v1 holdings step stays whole inside the v1 routine in LAB › Retired (views/tonight/RetiredTonightViews.tsx). */
import { WatchStrip } from "@/components/dash/WatchStrip";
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
import { HoldingsClean } from "./HoldingsClean";

export interface Strip { session?: string; state: { router?: string | null; effective_state?: string | null; small_mid_state?: string | null; phase?: string | null }; tonight_mood?: { mood?: string } | null }
export interface MoodCal { tonight_session?: string; sessions?: Record<string, CalSession> }
export interface MState { session?: string; router?: { state?: { value?: string } }; phase?: { value?: string }; days_since_flush?: { value?: number } }
export interface Alerts { events?: unknown[] }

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
  /* clean look (12 Nov 2026): the same documents drawn natively in the DESK's language (HoldingsClean); this component stays the classic look */
  if (typeof document !== "undefined" && document.documentElement.dataset.look === "clean") return (
    <div className="satmaps-app dc-root" data-screen="holdings-clean" data-look="clean">
      <div className="sm-root"><Masthead current="holdings" onNav={onNav} /></div>
      <HonestyLine screen="holdings" el="H-HON" what="what I hold" doText="hold, trim or exit at the open" files={["positions_copilot.json", "exit_versions.json", "decision_strip.json"]} primary="positions_copilot.json" />
      <HoldingsClean ds={ds.doc} cal={cal.doc} ms={ms.doc} marketReady={ds.ready && cal.ready && ms.ready} f={pos.doc} ready={pos.ready} held={held} stale={stale} expected={F?.expected ?? null}
        vx={vx.doc} vxReady={vx.ready} alerts={pa.doc} legState={legState} legVersion={legVersion} onOpen={setOpen} onNav={onNav} drawers={<Drawers f={pos.doc} held={held} onNav={onNav} />} />
      {open && <StockOverlay sym={open} onClose={() => setOpen(null)} />}
    </div>);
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
            <Block n={3} q="When do I leave in this mood?" el="H2-B3"><ExitRule vx={vx.doc} ready={vx.ready} state={legState} version={legVersion} eff={ds.doc?.state.effective_state ?? ds.doc?.state.small_mid_state ?? null} /></Block>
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
        <p className="t2-h2" data-el="H2-HEAD-LARGE">{tierHeadline(router, "large")}{phase ? ` · ${(phase === "BOUNCE" ? "rebounding" : PHASE_WORDS[phase]) ?? phase.toLowerCase()}` : ""}{typeof days === "number" ? ` · ${days} sessions since the washout` : ""}</p>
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
  const H = held.length <= 4 ? 84 : 66; /* size class: roomy tracks up to 4 held, dense from 5 so 8 still fit 1000 px */
  return (
    <div className="h2-hero">
      <p className="h2-hsent" data-el="H2-HERO">{heroSentence(held)}</p>
      {stale && <p className="t2-grey" data-el="H2-STALE">Holdings as of {fmtDay(f.asof)}; the latest close is {fmtDay(expected)}.</p>}
      <p className="t2-list-h" data-rank-header>held now · as of {fmtDay(f.asof)} · sorted exit, trim, hold · all states (no per-mood data yet)</p>
      <ZoneKey />
      {held.length === 0 ? <Empty f={f} small={small} /> : (
        <ol className="h2-tiles" data-el="H2-TILES">
          {held.map((p, i) => <Tile key={symOf(p)} p={p} t={tracks[i]!} sc={sc} stale={stale} w={small ? 350 : 640} h={small ? 66 : H} dense={held.length > 5} onOpen={onOpen} />)}
        </ol>
      )}
      {/* dashboard pass (11 Nov): with nothing held, show what could be bought next: the DESK watch list (conviction.json) */}
      {ready && held.length === 0 && <div className="h2-watch" data-el="H2-WATCH"><p className="t2-list-h">watch list · confidence 0–100 · in this state</p><WatchStrip n={4} onOpen={onOpen} el="H2-WATCH-STRIP" /></div>}
    </div>
  );
}
/* the two regions every track carries, said once */
function ZoneKey() {
  return <p className="h2-zkey" data-chart-label><span><i className="h2-zsw is-danger" />below your stop: exit zone</span><span><i className="h2-zsw is-profit" />past the first sale: profit zone</span><span><i className="h2-zsw is-dot" />today</span></p>;
}

function Tile({ p, t, sc, stale, w, h, dense, onOpen }: { p: Position; t: Track; sc: [number, number]; stale: boolean; w: number; h: number; dense: boolean; onOpen: (s: string) => void }) {
  const KST = useStructure();
  const sym = symOf(p), v = verdictOf(p.decision?.state, p.decision?.action), ord = orderText(p), pol = policyOf(p);
  const hover = [`${v.word}${p.trade?.days_held != null ? ` · day ${p.trade.days_held}` : ""}`, p.decision?.headline, pol?.primary, damageWords(p.damage?.label) + exitSuffix(KST, sym)].filter(Boolean).join("\n");
  const act = !!ord && !stale;
  const copy = async () => { try { await navigator.clipboard?.writeText(ord!); toast(`Copied: ${ord}`); } catch { toast(`Copy failed. Order: ${ord}`); } };
  return (
    <li className={`h2-tile is-${v.kind}`} data-pos={sym} data-kind={v.kind} title={hover}>
      <div className="h2-meta">
        <span className={`h2-verdict is-${v.kind}`}>{v.word}</span>
        <span className="h2-mrow"><button type="button" className="t2-sym" onClick={() => onOpen(sym)}>{sym}</button>
          {ord && <span className="h2-copyw" {...(act ? { "data-act": "1" } : {})}><button type="button" className="h2-copy" onClick={() => void copy()} title={`${ord} (copies the order text; SatMaps never places orders)`}>Copy order</button></span>}</span>
        {/* above 5 holdings the why-line moves to the tile hover (text budget); it stays in the hover and in Read all values */}
        {!dense && <span className="h2-tl">{damageWords(p.damage?.label)}{p.trade?.days_held != null ? ` · day ${p.trade.days_held}` : ""}</span>}
      </div>
      <TrackSvg t={t} sc={sc} kind={v.kind} w={w} h={h} />
    </li>
  );
}

/* One holding on one line, in R from your buy. Regions: exit zone (below your stop, rust wash) | hold zone (paper) | profit zone (past the
   first sale, or past the stop-to-buy point when the leg has no partial; green wash). w/h = the pixel box it is drawn for, so 12 px labels stay 12 px.
   Labels go into three lanes (one above, two below) and never overlap; a label with no free lane is left to the hover. */
const CH = 7.3; /* IBM Plex Mono advance at 12 px */
function TrackSvg({ t, sc, kind, w, h, example = false }: { t: Track; sc: [number, number]; kind: string; w: number; h: number; example?: boolean }) {
  const W = w, [lo, hi] = sc, X = (r: number) => 14 + ((Math.max(lo, Math.min(hi, r)) - lo) / (hi - lo)) * (W - 28);
  /* h is a size class: >= 80 roomy (up to 4 held), else dense (5 to 8 held). Lanes sit 16 px apart so 12 px text never touches. */
  const band = h >= 80 ? 22 : 14, by = h >= 80 ? 20 : 17, y = by + band / 2, lanes = [by - 5, by + band + 13, by + band + 29], H = by + band + 34;
  const placed: { lane: number; a: number; b: number; x: number; s: string; cls?: string }[] = [];
  const put = (x0: number, s: string, order: number[], cls?: string) => {
    const half = (s.length * CH) / 2 + 4, x = Math.max(half, Math.min(W - half, x0));
    for (const lane of order) if (placed.every((p) => p.lane !== lane || x + half < p.a || x - half > p.b)) { placed.push({ lane, a: x - half, b: x + half, x, s, cls }); return; }
  };
  const fmtR = (r: number) => `${r >= 0 ? "+" : "−"}${Math.abs(r).toFixed(1)}R`;
  if (t.now != null) put(X(t.now), example ? "today" : `today ${fmtR(t.now)}`, [0, 1, 2], "is-now");
  if (t.stop != null) put(X(t.stop), example ? "your stop" : t.stopPctBelow == null ? "your stop" : t.stopPctBelow >= 0 ? `stop ${t.stopPctBelow}% below` : `${Math.abs(t.stopPctBelow)}% under stop`, [1, 2, 0]);
  put(X(0), "your buy", [1, 2, 0]);
  if (t.first != null) put(X(t.first), "first sale", [1, 2, 0]);
  if (t.be != null) put(X(t.be), "stop to buy", [1, 2, 0]);
  if (t.best != null) put(X(t.best), "best so far", [2, 1, 0]);
  if (t.cat != null) put(X(t.cat), "hard stop", [2, 1, 0]);
  const profitFrom = t.first ?? t.be;
  const zone = t.now == null ? "none" : t.stop != null && t.now < t.stop ? "danger" : profitFrom != null && t.now >= profitFrom ? "profit" : "hold";
  const tri = (x: number) => `M${x - 7},${y - 8} L${x + 7},${y} L${x - 7},${y + 8} Z`;
  return (
    <svg className={`h2-track${example ? " is-example" : ""}`} viewBox={`0 0 ${W} ${H}`} style={{ maxWidth: W }} role="img" data-example={example ? "1" : undefined} data-zone={zone}
      aria-label={example ? "Example layout, not a holding: exit zone below your stop, your buy, today, best so far, first sale and the profit zone on one line" : `${t.sym}: price ${t.now == null ? "not measured" : `${t.now.toFixed(1)} R from your buy`}, in the ${zone} zone, stop ${t.stopPctBelow ?? "?"}% below`}>
      {t.stop != null && <rect x="14" y={by} width={Math.max(0, X(t.stop) - 14)} height={band} className="h2-zdanger" />}
      {profitFrom != null && <rect x={X(profitFrom)} y={by} width={Math.max(0, W - 14 - X(profitFrom))} height={band} className="h2-zprofit" />}
      <line x1="14" x2={W - 14} y1={y} y2={y} className="h2-axis" />
      {t.now != null && <line x1={X(0)} x2={X(t.now)} y1={y} y2={y} className={`h2-run is-${zone}`} />}
      {t.cat != null && <rect x={X(t.cat) - 5} y={y - 5} width="10" height="10" className="h2-cat" />}
      {t.stop != null && <rect x={X(t.stop) - 2} y={by - 3} width="4" height={band + 6} className="h2-stop" />}
      <path d={`M${X(0)},${y - 8} L${X(0) + 8},${y} L${X(0)},${y + 8} L${X(0) - 8},${y} Z`} className="h2-buy" />
      {t.be != null && <line x1={X(t.be)} x2={X(t.be)} y1={by - 3} y2={by + band + 3} className="h2-be" />}
      {t.first != null && <path d={tri(X(t.first))} className="h2-first" />}
      {t.best != null && <path d={`M${X(t.best) - 6},${by - 2} L${X(t.best)},${by - 9} L${X(t.best) + 6},${by - 2}`} className="h2-best" />}
      {t.now != null && <circle cx={X(t.now)} cy={y} r={h >= 80 ? 9 : 7} className={`h2-now is-${zone}`} />}
      {placed.map((l) => <text key={l.s} data-chart-label x={l.x} y={lanes[l.lane]} textAnchor="middle" className={l.cls}>{l.s}</text>)}
    </svg>
  );
}

/* the empty state: a key (no symbol, no numbers) and one next step to get holdings in; the other two ways are secondary */
const KEY: Track = { sym: "example", cat: -2, stop: -1, now: 0.6, best: 1.3, first: 2.2, be: null, stopPctBelow: null };
function Empty({ f, small }: { f: PosFile; small: boolean }) {
  const src = sourcesOf(f), man = src.find((s) => s.id === "manual"), zer = src.find((s) => s.id === "zerodha"), dh = src.find((s) => s.id === "dhan");
  return (
    <div className="h2-empty">
      <div className="h2-key" data-el="H2-GHOST">
        <TrackSvg t={KEY} sc={[-2.4, 2.9]} kind="hold" w={small ? 330 : 640} h={84} example />
        <p className="h2-keycap" data-chart-label>example: each holding draws one track like this</p>
      </div>
      <div className="h2-add" data-el="H2-ADD">
        <p className="h2-next" data-source="manual" title={man?.hover}><span className="h2-stepn" aria-hidden="true">→</span><span><b>Next step: type in what you hold</b><span className="h2-nsub">name, shares, buy price, buy date, your stop</span></span></p>
        <p className="h2-alt">Or <span data-source="zerodha" title={zer?.hover}>import a Zerodha holdings export</span> · or <span data-source="dhan" title={dh?.hover}>log in to Dhan yourself</span> <span className="h2-ss">({dh?.status ?? "not read"})</span></p>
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
function ExitRule({ vx, ready, state, version, eff }: { vx: unknown; ready: boolean; state: string | null; version: string; eff: string | null }) {
  const [all, setAll] = useState(false);
  if (!ready) return <p className="t2-grey">Exit rule loading.</p>;
  const leg = legOf(vx, version, state);
  if (!vx || !leg) return <p className="t2-grey" data-el="H2-EXIT">Exit rule not read · exit_versions.json {vx ? `has no ${version} leg for ${state ?? "this state"}` : "is missing"}.</p>;
  const other = legOf(vx, version, state === "CHOPPY" ? "EXPANDING" : "CHOPPY");
  const ruleMood = MOOD_OF_STATE[state ?? ""] ?? null, effMood = MOOD_OF_STATE[eff ?? ""] ?? null, differ = !!ruleMood && !!effMood && ruleMood !== effMood;
  return (
    <div className="h2-exit" data-el="H2-EXIT">
      <p className="t2-list-h" data-el="H2-EXIT-H">
        <span title={`The copilot's exit leg reads the large-cap (router) state: ${state}. Tonight's effective (small and mid) state: ${eff}. Version ${version}: ${leg.label ?? ""}`}>in this state</span> ·{" "}
        <button type="button" className="h2-all" aria-pressed={all} onClick={() => setAll((x) => !x)}>{all ? "this state only" : "all states"}</button>
      </p>
      {ruleMood && effMood && (
        <div className={`h2-mm${differ ? " is-differ" : ""}`} data-el="H2-MISMATCH" data-differ={differ ? "1" : "0"}>
          <svg viewBox="0 0 420 40" role="img" aria-label={`Tonight's mood for small and mid caps: ${effMood}. The exit rule reads the large-cap mood: ${ruleMood}.${differ ? " They differ." : ""}`}>
            <rect x="2" y="6" width="26" height="26" className={`h2-msw m-${effMood}`} />
            <text data-chart-label x="36" y="17">tonight</text><text data-chart-label x="36" y="31" className="h2-mbig">{effMood} (small, mid)</text>
            <text data-chart-label x="210" y="29" textAnchor="middle" className={differ ? "h2-mne" : "h2-meq"}>{differ ? "≠" : "="}</text>
            <rect x="236" y="6" width="26" height="26" className={`h2-msw m-${ruleMood}`} />
            <text data-chart-label x="270" y="17">exit rule reads</text><text data-chart-label x="270" y="31" className="h2-mbig">{ruleMood} (large caps)</text>
          </svg>
          {differ && <p className="h2-mline">The exit rule follows large caps, not tonight&apos;s mood.</p>}
        </div>
      )}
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
export function Drawers({ f, held, onNav }: { f: PosFile | null; held: Position[]; onNav: (t: string) => void }) {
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
