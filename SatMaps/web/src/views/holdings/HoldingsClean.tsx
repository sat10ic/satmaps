/* HOLDINGS in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same functions as HoldingsV2 (positions_copilot.json, exit_versions.json, position_alerts.json, decision_strip.json,
   mood_calendar.json, market_state.json; holdingsV2 verdictOf / orderText / heroSentence / trackOf / scaleOf / legOf / limitBars / roomWord /
   sourcesOf / damageWords / fracWord; deskData buildRibbon / tierHeadline), handed in from HoldingsV2, so no number can differ between looks.
   Drawn by question: a tile row (held, trades used, loss today / this week / this month, open risk); hold, trim or exit as one card per
   holding with real daily candles and its buy / stop / hard stop / first-sale lines, a risk-unit scale and the reason; how much room the
   loss caps leave as bars filling toward each cap; when to leave as one simple scale per market mood; with nothing held, the ways to add
   holdings and the DESK's watch list as candle cards. The classic drawers sit unchanged in the last card. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { PHASE_WORDS } from "@/lib/plain";
import { useStructure, exitSuffix } from "@/lib/chips";
import { EXIT_TRAIL_WORDS, EXIT_CLOSE_WORDS } from "@/lib/polyEngine";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, STATE_WORD, type Mood } from "@/lib/deskData";
import { loadBars, type BarSet } from "@/lib/bars";
import { toast } from "@/components/foundation/GlobalKeys";
import { Card, Seg, Tile, useBars, WatchCard } from "@/views/desk/DeskClean";
import { TipProvider } from "@/views/desk/dash";
import { useJson, type TeachersFile } from "@/views/desk/Router";
import type { ConvictionFile } from "@/views/desk/Conviction";
import { useWidth } from "@/views/command/commandFace";
import {
  damageWords, fracWord, heroSentence, legOf, limitBars, orderText, policyOf, roomWord, scaleOf, sourcesOf, symOf, trackOf, verdictOf,
  type Kind, type Leg, type PosFile, type Position, type Track,
} from "./holdingsV2";
import type { Alerts, MoodCal, MState, Strip } from "./HoldingsV2";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./holdings-clean.css";

const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const rs = (v: number | null | undefined) => (v == null ? "–" : `₹${v.toLocaleString("en-IN", { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : 2 })}`);
const sg = (v: number, d = 1) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}`;
/* "+1R or +5%" -> "+1 risk unit or +5%": the face never prints the R shorthand */
const ru = (s: string) => s.replace(/([+−-]?\d+(?:\.\d+)?)R\b/g, (_m, n: string) => `${n} risk unit${Math.abs(parseFloat(n.replace("−", "-"))) === 1 ? "" : "s"}`);
const TONE: Record<Kind, "teal" | "amber" | "grey"> = { exit: "amber", trim: "amber", buy: "teal", hold: "teal", check: "grey" };
/* the classic empty-state example track (HoldingsV2 KEY): no symbol, no numbers on the face */
/* a bare percentage drawn as a small svg label (EP's rule: a bare value sits in a chart; its window is in the words beside it) */
function N({ t, fs = 13 }: { t: string; fs?: number }) {
  const w = Math.ceil(t.length * fs * 0.62) + 2, h = Math.round(fs * 1.05);
  return <svg className="hc-n" width={w} height={h} viewBox={`0 0 ${w} ${h}`} role="img" aria-label={t}><text x={0} y={Math.round(fs * 0.84)} style={{ fontSize: fs }}>{t}</text></svg>;
}
/* plain window words per loss cap and when a reached cap lets new entries again (web/tools/risk_limits.py LOCK RESET) */
const CAP_WORDS: Record<string, [string, string]> = { day: ["today’s loss", "the next session’s open"], week: ["this week’s loss", "the first session of next week"], month: ["this month’s loss", "the first session of next month"], account: ["the drop from the peak", "you reset it yourself"] };
const KEY: Track = { sym: "example", cat: -2, stop: -1, now: 0.6, best: 1.3, first: 2.2, be: null, stopPctBelow: null };

export interface HoldingsCleanProps {
  ds: Strip | null; cal: MoodCal | null; ms: MState | null; marketReady: boolean;
  f: PosFile | null; ready: boolean; held: Position[]; stale: boolean; expected: string | null;
  vx: unknown; vxReady: boolean; alerts: Alerts | null; legState: string | null; legVersion: string;
  onOpen: (s: string) => void; onNav: (t: string) => void; drawers: ReactNode;
}

export function HoldingsClean(p: HoldingsCleanProps) {
  const { ds, cal, ms, f, held } = p;
  /* band: the classic Band's inputs and expressions */
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? ds?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const largeLine = `${tierHeadline(router, "large")}${phase ? ` · ${(phase === "BOUNCE" ? "rebounding" : PHASE_WORDS[phase]) ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  /* answers */
  const kinds = held.map((x) => verdictOf(x.decision?.state, x.decision?.action));
  const nExit = kinds.filter((k) => k.kind === "exit").length, nTrim = kinds.filter((k) => k.kind === "trim").length, nHold = kinds.filter((k) => k.kind === "hold").length;
  const l = f?.limits, cap = l?.capacity, tc = f?.guardrails?.trade_caps, bars = limitBars(l);
  const bar = (k: string) => bars.find((b) => b.key === k) ?? null;
  const usedTone = (b: ReturnType<typeof bar>): "teal" | "amber" => (b && (b.hit || (b.pct < 0 && Math.abs(b.pct) / Math.abs(b.limit) >= 0.75)) ? "amber" : "teal");
  const tracks = held.map((x) => trackOf(x, legOf(p.vx, policyOf(x)?.version, policyOf(x)?.router_state)));
  const sc = scaleOf(tracks);
  const cv = useJson<ConvictionFile>("conviction.json"), teachers = useJson<TeachersFile>("teachers.json");
  const focus = held.length === 0 ? (cv?.focus ?? []).slice(0, 4) : [], barsets = useBars(focus);
  const leg = legOf(p.vx, p.legVersion, p.legState);
  const loss = (k: string, label: string, el: string, what: string, win: string) => {
    const b = bar(k);
    return <Tile el={el} tone={b ? usedTone(b) : "ink"} label={label} value={b ? <><N t={`${b.pct}%`} fs={32} /><small>{` of ${b.limit}% ${win}`}</small></> : "–"} sub={b ? `${what} · ${b.hit ? "cap reached: no new entries" : "room left"}` : "loss caps not read"} />;
  };
  const t1 = held.length === 0 ? "1 · No holdings on file: add them to get hold, trim or exit each night"
    : `1 · ${held.map((x, i) => ({ s: symOf(x), v: kinds[i]! })).filter((x) => x.v.kind !== "hold").map((x) => `${x.s}: ${x.v.word.charAt(0).toLowerCase()}${x.v.word.slice(1)}`).concat(nHold ? [`${nHold} to hold`] : []).join(" · ")}`;
  /* card 2 title from the same values as the bars: a cap reached (hit) or within web/tools/risk_limits.py warn_fraction (0.75) of it
     is named with its numbers; only when no bar is amber does the title carry the copilot's own room word */
  const hitB = bars.filter((b) => b.hit), warnB = bars.filter((b) => !b.hit && b.pct < 0 && Math.abs(b.pct) / Math.abs(b.limit) >= 0.75);
  const roomTitle = !l ? "2 · How much room is left?" : hitB.length ? `2 · Loss cap reached: ${hitB.map((b) => `${CAP_WORDS[b.key]![0]} is ${b.pct}% of the ${b.limit}% cap, no new entries until ${CAP_WORDS[b.key]![1]}`).join("; ")}`
    : warnB.length ? `2 · Close to a loss cap: ${warnB.map((b) => `${CAP_WORDS[b.key]![0]} is ${b.pct}% of the ${b.limit}% cap; new entries stop at ${b.limit}%`).join("; ")}` : `2 · ${roomWord(l)}`;
  const legMood = leg ? MOOD_OF_STATE[leg.state] ?? leg.state.toLowerCase() : null;
  const t3 = !leg ? "3 · When do I leave?" : `3 · When large caps are ${legMood}: ${legPlain(leg)}`;

  return (
    <TipProvider>
      <main className="dc hc" data-el="HC" data-screen="holdings-clean">
        <header className="dc-head hc-head">
          <div className="hc-headl">
            <h1>What I hold</h1>
            <p className={`hc-hero${nExit ? " is-dn" : ""}`} data-el="HC-HERO">{!p.ready ? "Holdings loading." : !f ? "Holdings file not read tonight · positions_copilot.json is missing." : heroSentence(held)}</p>
            {!p.marketReady ? <p className="dc-meta">Market read loading.</p> : !ds && !ms ? <p className="dc-meta" data-missing="1">Market read not built tonight.</p> :
              <p className="dc-meta" data-el="HC-META">{`${day(f?.asof ?? tonight)} close · `}<span data-el="HC-HEAD-SMALL" title={`Effective state ${eff ?? "not read"}: decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}.`}>{tierHeadline(eff, "small")}</span>{" · "}<span data-el="HC-HEAD-LARGE">{largeLine}</span></p>}
            {p.stale && f && <p className="hc-stale" data-el="HC-STALE">Holdings as of {day(f.asof)}; the latest close is {day(p.expected)}.</p>}
          </div>
          <div className="cc-mood hc-mood" data-el="HC-MOOD">
            <p className="cc-mood-h">{`Large-cap mood, last ${cells.length} sessions`}</p>
            {cells.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="HC-RIBBON" data-n={cells.length} role="img" aria-label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`}>
              {cells.map((x) => <i key={x.date} className={`is-${x.mood ?? "none"}${x.today ? " is-today" : ""}`} data-date={x.date} data-mood={x.mood ?? ""} title={`${day(x.date)}: ${x.mood ?? "not recorded"}${x.today ? " (today)" : ""}`} />)}
            </div> : <p className="dc-empty">Mood history not built yet.</p>}
            <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined</span></p>
          </div>
        </header>

        <div className="dc-tiles" data-el="HC-TILES">
          <Tile el="HC-T-HELD" tone={nExit ? "amber" : "ink"} label="Held now" value={cap?.max_positions != null ? <>{held.length}<small>{` of ${cap.max_positions} slots`}</small></> : held.length}
            sub={!f ? "holdings file not read" : held.length === 0 ? `nothing on file · as of ${day(f.asof)}` : `${nExit} to exit · ${nTrim} to trim at the open`} />
          <Tile el="HC-T-TRADES" tone={tc?.today?.hit ? "amber" : "ink"} label="New trades used today" value={tc?.today ? <>{tc.today.count ?? 0}<small>{` of ${tc.today.cap}`}</small></> : "–"}
            sub={tc ? `${tc.entries_left_next_session ?? "?"} left for ${day(tc.next_session)} · ${tc.week?.count ?? 0} of ${tc.week?.cap} this week` : "daily cap not read"} />
          {loss("day", "Loss today", "HC-T-DAY", "daily loss cap", "today")}
          {loss("week", "Loss this week", "HC-T-WEEK", "weekly loss cap", "this week")}
          {loss("month", "Loss this month", "HC-T-MONTH", "monthly loss cap", "this month")}
          <Tile el="HC-T-RISK" tone={cap?.heat_ok === false ? "amber" : "ink"} label="Open risk today" value={cap?.open_risk_pct != null ? <><N t={`${cap.open_risk_pct}%`} fs={32} /><small>{` of ${cap.heat_limit_pct}% cap today`}</small></> : "–"}
            sub={cap ? `lost if every stop hits · ${rs(cap.open_risk_rs ?? 0)}` : "not read"} />
        </div>

        <div className="dc-grid">
          <Card el="HC-OPENC" span={held.length ? "is-12" : "is-5"} title={t1}
            sub={f ? <span data-el="HC-RANK" data-rank-header>{`Held now, as of ${day(f.asof)} · sorted exit, trim, hold · every market state together (no per-state data yet)`}</span> : undefined}>
            {!p.ready ? <p className="dc-empty">Holdings loading.</p> : !f ? <p className="dc-empty" data-missing="1">Holdings file not read tonight.</p>
              : held.length === 0 ? <AddWays f={f} /> : <>
                <div className="hc-cards" data-el="HC-CARDS" data-n={held.length}>{held.map((x, i) => <HoldCard key={symOf(x)} asof={f.asof ?? null} p={x} t={tracks[i]!} sc={sc} stale={p.stale} leg={legOf(p.vx, policyOf(x)?.version, policyOf(x)?.router_state)} onOpen={p.onOpen} />)}</div>
                <p className="dc-legend hc-key"><span><i className="hc-k-buy" />your buy</span><span><i className="hc-k-stop" />your stop</span><span><i className="hc-k-hard" />hard stop</span><span><i className="hc-k-first" />first sale</span><span><i className="hc-k-exit" />below your stop: exit zone</span><span><i className="hc-k-profit" />past the first sale: profit zone</span><span>scale in risk units: 1 = your buy price minus your stop</span></p>
              </>}
            {f && <After f={f} alerts={p.alerts} />}
          </Card>

          <Card el="HC-ROOMC" span={held.length ? "is-6" : "is-7"} title={roomTitle}
            sub={<span data-el="HC-ROOM-SUB">Loss so far against each cap · bar fills toward the cap: teal while there is room, amber when close · sorted by window · every market state together (no per-state data yet)</span>}>
            {l && (hitB.length > 0 || warnB.length > 0) && <p className="hc-roomword" data-el="HC-ROOMWORD">{`Copilot’s account state tonight: ${roomWord(l)}`}</p>}
            {!p.ready ? <p className="dc-empty">Account limits loading.</p> : !l ? <p className="dc-empty" data-el="HC-LIMITS" data-missing="1">Account limits not built tonight.</p> : <Room f={f!} />}
          </Card>

          <Card el="HC-EXITC" span={held.length ? "is-6" : "is-12"} title={t3}
            sub={leg ? <span data-el="HC-EXIT-SUB" title={`The copilot's exit leg reads the large-cap (router) state: ${p.legState}. Tonight's effective (small and mid) state: ${eff}. Version ${p.legVersion}: ${leg.label ?? ""}`}>The exit rule {held.length ? "your holdings use" : "a new holding would use"} in this state · scale in risk units from your buy</span> : undefined}>
            {!p.vxReady ? <p className="dc-empty">Exit rule loading.</p> : <ExitCard vx={p.vx} leg={leg} state={p.legState} version={p.legVersion} eff={eff} />}
          </Card>

          {held.length === 0 && p.ready && (
            <Card el="HC-WATCHC" span="is-12" title={focus[0] ? `4 · You could buy next: ${focus[0].s} leads the watch list, confidence ${focus[0].score} of 100 tonight` : "4 · What could I buy next?"}
              sub={<span data-el="HC-WATCH-H">Top {focus.length || 4} of tonight’s DESK watch list · confidence 0–100 · in this state · daily candles, teal band = buy zone, amber dashed line = out below</span>}
              side={<span className="dc-link"><button type="button" onClick={() => p.onNav("desk")}>the full list on the DESK →</button></span>}>
              {focus.length ? <div className="dc-watches hc-watches" data-el="HC-WATCH">{focus.map((r) => (
                <div key={r.s} className="hc-wwrap" data-sym={r.s} data-score={r.score} title={`${r.s} · confidence ${r.score} of 100 (${r.confidence})\n${r.setup}${r.theme ? ` · ${r.theme}` : ""}\n${r.watch}\n${r.wrong}`}>
                  <WatchCard r={r} set={barsets[r.s]} teachers={teachers} sel={false} dim={false} onSelect={() => p.onOpen(r.s)} />
                </div>))}</div>
                : <p className="dc-empty" data-el="HC-WATCH" data-missing="1">{cv === undefined ? "Watch list loading." : cv ? "No name earns a place on the watch list tonight." : "Watch list not built tonight."}</p>}
            </Card>)}

          <Card el="HC-MORE" span="is-12" title="Explain this screen" sub="What each word means, how to add holdings and every value behind the page">
            <p className="hc-explain" data-el="HC-EXPLAIN">Risk unit = your buy price minus your stop, per share: +1 means you are up by what you risked, −1 means your stop has hit. Hard stop = the level the copilot sells at whatever happens. First sale = the exit rule’s first partial sell into strength.</p>
            {p.drawers}
          </Card>
        </div>
        <p className="dc-foot" title="Analytics tool — not investment advice and not research. SatMaps never places orders: Copy order copies the text for you to place it yourself.">Analytics, not advice · SatMaps never places orders</p>
      </main>
    </TipProvider>
  );
}

/* "+1R or +5%" -> "+1 risk unit or +5% above your buy, any day you hold it" (a percentage carries its window) */
/* web/tools/archetypes.py partial_level + simulate: R1_OR_5PCT sells at the LOWER of +1R and +5% above the buy, filled when a session's high reaches it */
const firstPlain = (w: string) => (/^\+1R or \+5%$/.test(w) ? "the lower of +1 risk unit and +5% above your buy, when a day’s high reaches it" : ru(w));
/* the exit leg in plain words (title of card 3) */
function legPlain(leg: Leg): string {
  const first = leg.firstWord ? `sell ${fracWord(leg.frac)} at ${firstPlain(leg.firstWord)}${leg.beAfterFirst ? ", then move your stop to your buy" : ""}` : null;
  const be = leg.beR != null ? `keep your stop until ${sg(leg.beR)} risk units, then move it to your buy` : null;
  return [first, be, "trail the rest"].filter(Boolean).join("; ");
}

/* ---------- 1 · one card per holding: verdict word, real candles with the plan's lines, risk-unit scale, the reason ---------- */
function HoldCard({ p, asof, t, sc, stale, leg, onOpen }: { p: Position; asof: string | null; t: Track; sc: [number, number]; stale: boolean; leg: Leg | null; onOpen: (s: string) => void }) {
  const KST = useStructure();
  const sym = symOf(p), v = verdictOf(p.decision?.state, p.decision?.action), ord = orderText(p), pol = policyOf(p);
  const hover = [`${v.word}${p.trade?.days_held != null ? ` · day ${p.trade.days_held}` : ""}`, p.decision?.headline, pol?.primary, damageWords(p.damage?.label) + exitSuffix(KST, sym)].filter(Boolean).join("\n");
  const act = !!ord && !stale;
  const copy = async () => { try { await navigator.clipboard?.writeText(ord!); toast(`Copied: ${ord}`); } catch { toast(`Copy failed. Order: ${ord}`); } };
  const [set, setSet] = useState<BarSet | null | undefined>(undefined);
  useEffect(() => { let live = true; void loadBars(sym, p.trade?.close ?? 0).then((b) => { if (live) setSet(b); }); return () => { live = false; }; }, [sym, p.trade?.close]);
  const r = p.trade?.r_now ?? null, pnl = p.trade?.pnl_rs ?? null, tone = TONE[v.kind];
  return (
    <div className={`hc-card is-${tone}`} data-el="HC-CARD" data-pos={sym} data-kind={v.kind} data-word={v.word} data-order={ord ?? ""} data-r={r ?? ""} data-days={p.trade?.days_held ?? ""} data-pnl={pnl ?? ""}
      data-bars={set?.bars.length ?? 0} data-chart={set?.kind ?? (set === null ? "none" : "loading")} title={hover}>
      <div className="hc-card-h">
        <h3 className={`hc-verdict is-${tone}`}>{v.word}</h3>
        {ord && <span className="hc-copyw" data-act={act ? "1" : undefined}><button type="button" className="hc-copy" onClick={() => void copy()} title={`${ord} (copies the order text; SatMaps never places orders)`}>Copy order</button></span>}
      </div>
      <p className="hc-id"><button type="button" className="tn-sym hc-sym" onClick={() => onOpen(sym)}>{sym}</button>
        <span>{p.trade?.days_held != null ? `day ${p.trade.days_held} held` : "days held not read"}{p.qty != null ? ` · ${p.qty.toLocaleString("en-IN")} shares at ${rs(p.avg_price)}` : ""}</span></p>
      <HoldChart p={p} set={set} leg={leg} asof={asof} />
      <p className="hc-nums">
        <span><b className={r == null ? "" : r >= 0 ? "is-up" : "is-dn"} data-el="HC-R">{r == null ? "–" : sg(r)}</b><span data-share="label">risk units since you bought</span></span>
        <span><b className={pnl == null ? "" : pnl >= 0 ? "is-up" : "is-dn"} data-el="HC-PNL">{pnl == null ? "–" : `${pnl >= 0 ? "+" : "−"}${rs(Math.abs(pnl))}`}</b><span data-share="label">{pnl == null ? "rupees not on file" : "gain or loss in rupees"}</span></span>
        <span><b data-el="HC-STOPPCT" className={t.stopPctBelow != null && t.stopPctBelow < 0 ? "is-dn" : ""}>{t.stopPctBelow == null ? "–" : <N t={`${Math.abs(t.stopPctBelow)}%`} fs={19} />}</b><span data-share="label">{t.stopPctBelow == null ? "no stop on file" : t.stopPctBelow >= 0 ? "to your stop from today’s close" : "under your stop at today’s close"}</span></span>
      </p>
      <RiskScale t={t} sc={sc} />
      <p className="hc-why" data-el="HC-WHY">{p.decision?.headline ?? "No reason written tonight."}<span className="hc-dmg">{` ${damageWords(p.damage?.label)}${exitSuffix(KST, sym)}.`}</span></p>
    </div>
  );
}

/* real daily candles with the plan's price lines: your buy, your stop, the hard stop and the first sale (or the stop-to-buy level) */
function HoldChart({ p, set, leg, asof }: { p: Position; set: BarSet | null | undefined; leg: Leg | null; asof: string | null }) {
  const [ref, W0] = useWidth<HTMLDivElement>(360);
  const W = Math.max(200, W0), H = 160, RL = 128;
  const all = set?.bars ?? [], ei = p.entry_date ? all.findIndex((b) => b.t >= p.entry_date!) : -1;
  const start = Math.max(0, Math.min(all.length - 40, ei >= 0 ? ei - 25 : all.length - 60)), bars = all.slice(start), n = bars.length;
  const R = p.levels?.R_per_share ?? null, buy = p.avg_price ?? null;
  type L = { k: string; v: number; cls: string; label: string };
  const lines: L[] = [];
  if (buy != null) lines.push({ k: "buy", v: buy, cls: "hc-l-buy", label: `buy ${rs(buy)}` });
  if (p.levels?.trading_stop != null) lines.push({ k: "stop", v: p.levels.trading_stop, cls: "hc-l-stop", label: `stop ${rs(p.levels.trading_stop)}` });
  if (p.levels?.catastrophic?.level != null) lines.push({ k: "hard", v: p.levels.catastrophic.level, cls: "hc-l-hard", label: `hard stop ${rs(p.levels.catastrophic.level)}` });
  /* the first sale on the price axis: your buy + first-sale risk units × risk per share (the same point the classic track draws on its R scale) */
  /* first-sale price as web/tools/archetypes.py partial_level computes it: +firstR × risk, or for "+1R or +5%" the lower of that and buy × 1.05 */
  const firstPx = buy != null && R && leg?.firstR != null ? (/\+5%/.test(leg.firstWord ?? "") ? Math.min(buy + leg.firstR * R, buy * 1.05) : buy + leg.firstR * R) : null;
  if (firstPx != null) lines.push({ k: "first", v: firstPx, cls: "hc-l-first", label: `first sale ${rs(Math.round(firstPx * 100) / 100)}` });
  else if (buy != null && R && leg?.beR != null) lines.push({ k: "be", v: buy + leg.beR * R, cls: "hc-l-first", label: `stop to buy ${rs(buy + leg.beR * R)}` });
  const lo = Math.min(...bars.map((b) => b.l), ...lines.map((x) => x.v)) * 0.995, hi = Math.max(...bars.map((b) => b.h), ...lines.map((x) => x.v)) * 1.005;
  const step = n ? (W - RL) / n : 1, bw = Math.max(1.5, step * 0.62), X = (i: number) => (i + 0.5) * step, Y = (val: number) => 6 + (1 - (val - lo) / (hi - lo || 1)) * (H - 12);
  /* labels at the right edge, pushed apart so 12 px text never touches */
  const labs = lines.map((x) => ({ ...x, y: Y(x.v) + 4 })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < labs.length; i++) if (labs[i]!.y - labs[i - 1]!.y < 16) labs[i]!.y = labs[i - 1]!.y + 16;
  const over = labs.length ? labs[labs.length - 1]!.y - (H - 2) : 0; if (over > 0) labs.forEach((x) => { x.y -= over; });
  const ex = ei >= start ? X(ei - start) - step / 2 : null;
  /* the verdict and levels are as of the positions file; when this copy holds later candles, mark where the verdict was made */
  const lastT = bars[n - 1]?.t ?? null, ai = asof && lastT && lastT > asof ? bars.reduce((m, b, i) => (b.t <= asof ? i : m), -1) : -1, ax = ai >= 0 ? X(ai) + step / 2 : null;
  const dm = (iso: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  return (
    <div className="hc-chart" ref={ref}>
      {n ? <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" data-n={n} aria-label={`${symOf(p)}: last ${n} daily ${set!.kind === "ohlc" ? "candles" : "close-to-close bars"} with your buy, stop, hard stop and first sale`}>
        <title>{`${symOf(p)}: ${n} sessions to ${day(bars[n - 1]?.t)}${p.entry_date ? ` · bought ${day(p.entry_date)}` : ""} · source ${set!.src}`}</title>
        {ex != null && <rect className="hc-held" x={ex} y={0} width={Math.max(0, W - RL - ex)} height={H} />}
        {lines.map((x) => <line key={x.k} className={x.cls} data-line={x.k} data-v={x.v} x1={0} x2={W - RL + 4} y1={Y(x.v)} y2={Y(x.v)} />)}
        {bars.map((b, i) => { const up = b.c >= b.o; return <g key={b.t} className={`dc-cdl ${up ? "is-up" : "is-down"}`}>
          {b.h > Math.max(b.o, b.c) || b.l < Math.min(b.o, b.c) ? <line x1={X(i)} x2={X(i)} y1={Y(b.h)} y2={Y(b.l)} /> : null}
          <rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(b.o, b.c))} height={Math.max(1, Math.abs(Y(b.o) - Y(b.c)))} /></g>; })}
        {ax != null && <line className="hc-asof" data-el="HC-ASOF-LINE" data-asof={asof!} x1={ax} x2={ax} y1={0} y2={H} />}
        {labs.map((x) => <text key={x.k} className={`hc-lab ${x.cls}`} x={W - RL + 8} y={x.y}>{x.label}</text>)}
      </svg> : set === null ? <p className="dc-empty hc-nochart" data-share="label">No daily prices for this name in this copy.</p> : <p className="dc-empty hc-nochart" data-share="label">Loading prices…</p>}
      {ax != null && <p className="hc-asofl" data-share="label" data-el="HC-ASOF" data-asof={asof!} data-last={lastT!}><i />{`verdict as of ${dm(asof!)}; candles to ${dm(lastT!)}`}</p>}
    </div>
  );
}

/* where the holding sits in risk units from the buy: exit zone | hold | profit zone, today's dot, best so far, hard stop (classic track, drawn anew) */
function RiskScale({ t, sc, example = false }: { t: Track; sc: [number, number]; example?: boolean }) {
  const [ref, W0] = useWidth<HTMLDivElement>(320);
  const W = Math.max(220, W0), [lo, hi] = sc, P = 12, X = (r: number) => P + ((Math.max(lo, Math.min(hi, r)) - lo) / (hi - lo)) * (W - 2 * P);
  const by = 22, bh = 10, y = by + bh / 2, lanes = [14, by + bh + 16, by + bh + 32], H = by + bh + 38, CH = 6.6;
  const placed: { lane: number; a: number; b: number; x: number; s: string; cls?: string }[] = [];
  const put = (x0: number, s: string, order: number[], cls?: string) => {
    const half = (s.length * CH) / 2 + 4, x = Math.max(half, Math.min(W - half, x0));
    for (const lane of order) if (placed.every((q) => q.lane !== lane || x + half < q.a || x - half > q.b)) { placed.push({ lane, a: x - half, b: x + half, x, s, cls }); return; }
  };
  if (t.now != null) put(X(t.now), example ? "today" : `today ${sg(t.now)}`, [0, 1, 2], "is-now");
  if (t.stop != null) put(X(t.stop), "your stop", [1, 2, 0]);
  put(X(0), "your buy", [1, 2, 0]);
  if (t.first != null) put(X(t.first), "first sale", [1, 2, 0]);
  if (t.be != null) put(X(t.be), "stop to buy", [1, 2, 0]);
  if (t.best != null) put(X(t.best), example ? "best so far" : `best ${sg(t.best)}`, [2, 1, 0]);
  if (t.cat != null) put(X(t.cat), "hard stop", [2, 1, 0]);
  const profitFrom = t.first ?? t.be;
  const zone = t.now == null ? "none" : t.stop != null && t.now < t.stop ? "danger" : profitFrom != null && t.now >= profitFrom ? "profit" : "hold";
  return (
    <div className="hc-scale" ref={ref} data-el={example ? "HC-EXAMPLE" : "HC-SCALE"} data-zone={zone} data-now={t.now ?? ""} data-best={t.best ?? ""} data-stop={t.stop ?? ""} data-first={t.first ?? ""} data-be={t.be ?? ""} data-cat={t.cat ?? ""} data-example={example ? "1" : undefined}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={example ? "Example, not a holding: exit zone below your stop, your buy, today, best so far, first sale and the profit zone on one scale" : `${t.sym}: ${t.now == null ? "price not measured" : `${sg(t.now)} risk units from your buy`}, in the ${zone === "danger" ? "exit" : zone} zone`}>
        <rect x={P} y={by} width={W - 2 * P} height={bh} rx={5} className="hc-s-track" />
        {t.stop != null && <rect x={P} y={by} width={Math.max(0, X(t.stop) - P)} height={bh} rx={5} className="hc-s-exit" />}
        {profitFrom != null && <rect x={X(profitFrom)} y={by} width={Math.max(0, W - P - X(profitFrom))} height={bh} rx={5} className="hc-s-profit" />}
        {t.now != null && <rect x={Math.min(X(0), X(t.now))} y={y - 2} width={Math.abs(X(t.now) - X(0))} height={4} className={`hc-s-run is-${zone}`} />}
        {t.cat != null && <circle cx={X(t.cat)} cy={y} r={5} className="hc-s-hard" />}
        {t.stop != null && <rect x={X(t.stop) - 1.5} y={by - 4} width={3} height={bh + 8} className="hc-s-stop" />}
        <rect x={X(0) - 5} y={y - 5} width={10} height={10} transform={`rotate(45 ${X(0)} ${y})`} className="hc-s-buy" />
        {t.be != null && <rect x={X(t.be) - 1} y={by - 4} width={2} height={bh + 8} className="hc-s-be" />}
        {t.first != null && <path d={`M${X(t.first) - 6},${y - 7} L${X(t.first) + 6},${y} L${X(t.first) - 6},${y + 7} Z`} className="hc-s-first" />}
        {t.best != null && <path d={`M${X(t.best) - 5},${by + bh + 6} L${X(t.best)},${by + bh + 1} L${X(t.best) + 5},${by + bh + 6}`} className="hc-s-best" />}
        {t.now != null && <circle cx={X(t.now)} cy={y} r={7} className={`hc-s-now is-${zone}`} />}
        {placed.map((q) => <text key={q.s} x={q.x} y={lanes[q.lane]} textAnchor="middle" className={`hc-sl${q.cls ? ` ${q.cls}` : ""}`}>{q.s}</text>)}
      </svg>
    </div>
  );
}

/* the empty state: three ways to add holdings, one is the next step; an example scale shows what each holding will get */
function AddWays({ f }: { f: PosFile }) {
  const src = sourcesOf(f), man = src.find((s) => s.id === "manual"), zer = src.find((s) => s.id === "zerodha"), dh = src.find((s) => s.id === "dhan");
  return (
    <div className="hc-add" data-el="HC-ADD">
      <div className="hc-way is-next" data-source="manual" title={man?.hover}><span className="hc-wn">1</span><span><b>Next step: type in what you hold</b><em>name, shares, buy price, buy date, your stop</em></span><i className="hc-st" data-status={man?.status}>{man?.status === "missing" ? "not started" : man?.status}</i></div>
      <div className="hc-way" data-source="zerodha" title={zer?.hover}><span className="hc-wn">2</span><span><b>Or import a Zerodha holdings export</b><em>fills name, shares and buy price</em></span></div>
      <div className="hc-way" data-source="dhan" title={dh?.hover}><span className="hc-wn">3</span><span><b>Or log in to Dhan yourself</b><em>the copilot reads your broker holdings</em></span><i className="hc-st" data-status={dh?.status}>{dh?.status}</i></div>
      <h3 className="dc-h3 hc-h3">Each holding then gets a card and a scale like this one</h3>
      <RiskScale t={KEY} sc={[-2.4, 2.9]} example />
      <p className="dc-legend hc-key"><span><i className="hc-k-exit" />below your stop: exit zone</span><span><i className="hc-k-profit" />past the first sale: profit zone</span><span>example only, not a holding</span></p>
    </div>
  );
}

/* after the open: what else needs a look (classic After line, as four counts) */
function After({ f, alerts }: { f: PosFile; alerts: Alerts | null }) {
  const items: [string, string, number][] = [["watch", "sold, on re-entry watch", f.exitedWatch?.length ?? 0], ["alerts", "alerts", (f.alerts?.length ?? 0) + (alerts?.events?.length ?? 0)], ["cooldowns", "cooldowns after a loss", f.guardrails?.cooldown?.active?.length ?? 0], ["nostop", "held without a stop", f.guardrails?.no_stop?.length ?? 0]];
  return (
    <div className="hc-after" data-el="HC-AFTER" title="positions_copilot.json exitedWatch, alerts, guardrails.cooldown.active, guardrails.no_stop; position_alerts.json events">
      <h3 className="dc-h3 hc-h3">After the open, as of {day(f.asof)}</h3>
      <div className="hc-aft">{items.map(([k, w, n]) => <span key={k} data-k={k} data-n={n} className={n > 0 ? "is-on" : ""}><b>{n}</b>{w}</span>)}</div>
    </div>
  );
}

/* ---------- 2 · room: bars filling toward each cap, open risk, slots and new-trade squares ---------- */
function Room({ f }: { f: PosFile }) {
  const l = f.limits!, cap = l.capacity, tc = f.guardrails?.trade_caps, bars = limitBars(l);
  const heat = cap?.open_risk_pct ?? null, heatCap = cap?.heat_limit_pct ?? null;
  const sq = (n: number, on: number, cls: string) => Array.from({ length: n }, (_, i) => <i key={i} className={i < on ? `is-on ${cls}` : cls} />);
  const LAB: Record<string, string> = { day: "Today", week: "This week", month: "This month", account: "From peak, to today" };
  const WIN: Record<string, string> = { day: "today", week: "this week", month: "this month", account: "since the peak" };
  return (
    <div className="hc-room" title={`positions_copilot.json limits.state = ${l.state}; ${l.reason ?? ""} Profile ${l.profile ?? "?"}, capital Rs ${l.capital?.toLocaleString("en-IN") ?? "?"}. ${l.status ?? ""}`}>
      <div className="hc-limits" data-el="HC-LIMITS">{bars.map((b) => {
        const used = b.pct < 0 ? Math.min(1, Math.abs(b.pct) / Math.abs(b.limit)) : 0, close = b.hit || used >= 0.75;
        return (
          <div key={b.key} className={`hc-lrow${close ? " is-close" : ""}`} data-key={b.key} data-pct={b.pct} data-limit={b.limit} data-hit={b.hit ? "1" : "0"} title={`${b.label}: ${b.pct}% of a ${b.limit}% limit`}>
            <span className="hc-ll">{LAB[b.key] ?? b.label}</span>
            <span className="hc-lt"><i style={{ width: `${Math.max(used * 100, 0)}%` }} /><em data-share="label">{close ? "close to the cap" : `${Math.round((1 - used) * 100)}% of the room left ${WIN[b.key] ?? ""}`}</em></span>
            <b>{`${b.pct < 0 ? `${b.pct}% of ` : `${b.pct}% · cap `}${b.limit}% ${WIN[b.key] ?? ""}`}</b>
          </div>);
      })}</div>
      {heat != null && heatCap != null && (
        <div className={`hc-lrow is-heat${cap?.heat_ok === false ? " is-close" : ""}`} data-el="HC-HEAT" data-pct={heat} data-limit={heatCap} title={`limits.capacity.open_risk_pct ${heat}% (Rs ${cap?.open_risk_rs ?? 0}) vs heat_limit_pct ${heatCap}%. Risk per trade ${cap?.risk_per_trade_pct ?? "?"}% (Rs ${cap?.risk_per_trade_rs ?? "?"}).`}>
          <span className="hc-ll">At risk today</span>
          <span className="hc-lt"><i style={{ width: `${Math.min(100, (heat / heatCap) * 100)}%` }} /><em>lost if every stop hits</em></span>
          <b>{heat}% of {heatCap}% cap</b>
        </div>)}
      <div className="hc-sqrows">
        {cap?.max_positions != null && (
          <div className="hc-sqrow" data-el="HC-SLOTS" data-on={cap.open_positions ?? 0} data-max={cap.max_positions} title={`limits.capacity: ${cap.open_positions ?? 0} open, ${cap.slots_free ?? "?"} free, max ${cap.max_positions}`}>
            <span className="hc-ll">Slots</span><span className="hc-sqs">{sq(cap.max_positions, cap.open_positions ?? 0, "")}</span><b>{cap.open_positions ?? 0} of {cap.max_positions} used</b>
          </div>)}
        {tc?.today && (
          <div className="hc-sqrow" data-el="HC-ENTRIES" data-today={tc.today.count ?? 0} data-today-cap={tc.today.cap ?? 0} data-week={tc.week?.count ?? 0} data-week-cap={tc.week?.cap ?? 0} title={`guardrails.trade_caps: today ${tc.today.count ?? 0} of ${tc.today.cap ?? "?"}, week ${tc.week?.count ?? 0} of ${tc.week?.cap ?? "?"}; ${tc.entries_left_next_session ?? "?"} entries left on ${tc.next_session ?? "?"}`}>
            <span className="hc-ll">New trades</span>
            <span className="hc-sqs"><span className="hc-sqg" data-g="today">{sq(tc.today.cap ?? 0, tc.today.count ?? 0, "")}</span><span className="hc-sqg is-sm" data-g="week">{sq(tc.week?.cap ?? 0, tc.week?.count ?? 0, "is-sm")}</span></span>
            <b>{tc.today.count ?? 0} of {tc.today.cap} today · {tc.week?.count ?? 0} of {tc.week?.cap} this week</b>
          </div>)}
      </div>
      <p className="dc-legend hc-key"><span><i className="is-teal" />room used, still clear</span><span><i className="is-amber" />close to a cap</span><span><i className="hc-k-free" />free</span></p>
    </div>
  );
}

/* ---------- 3 · when to leave: the mood the rule reads vs tonight's, then one simple scale per mood ---------- */
function ExitCard({ vx, leg, state, version, eff }: { vx: unknown; leg: Leg | null; state: string | null; version: string; eff: string | null }) {
  const [all, setAll] = useState<"state" | "all">("state");
  if (!vx || !leg) return <p className="dc-empty" data-el="HC-EXIT" data-missing="1">Exit rule not read · exit_versions.json {vx ? `has no ${version} leg for ${state ?? "this state"}` : "is missing"}.</p>;
  const other = legOf(vx, version, state === "CHOPPY" ? "EXPANDING" : "CHOPPY");
  const ruleMood = MOOD_OF_STATE[state ?? ""] ?? null, effMood = MOOD_OF_STATE[eff ?? ""] ?? null, differ = !!ruleMood && !!effMood && ruleMood !== effMood;
  return (
    <div className="hc-exit" data-el="HC-EXIT" data-scope={all}>
      <div className="hc-exit-top">
        {ruleMood && effMood && (
          <div className={`hc-mm${differ ? " is-differ" : ""}`} data-el="HC-MISMATCH" data-differ={differ ? "1" : "0"} data-eff={effMood} data-rule={ruleMood}>
            <span className="hc-mmc"><i className={`is-${effMood}`} /><span><em>tonight, small and mid caps</em><b>{effMood}</b></span></span>
            <span className={`hc-mmop${differ ? " is-dn" : ""}`}>{differ ? "≠" : "="}</span>
            <span className="hc-mmc"><i className={`is-${ruleMood}`} /><span><em>the exit rule reads large caps</em><b>{ruleMood}</b></span></span>
            {differ && <p className="hc-mline">The exit rule follows large caps, not tonight’s mood.</p>}
          </div>)}
        {other && <Seg label="Which market moods" value={all} set={setAll} options={[["state", "This state"], ["all", "Both moods"]]} />}
      </div>
      <ExitScale leg={leg} />
      {all === "all" && other && <ExitScale leg={other} />}
    </div>
  );
}
function ExitScale({ leg }: { leg: Leg }) {
  const lo = -1.5, hi = 3.5, X = (r: number) => ((Math.max(lo, Math.min(hi, r)) - lo) / (hi - lo)) * 100;
  const mood = MOOD_OF_STATE[leg.state] ?? leg.state.toLowerCase();
  const trailFrom = Math.max(leg.firstR ?? 0, leg.beR ?? 0, 0.5);
  /* the classic ruler's hover, character for character (verify_holdings_clean.cjs compares it) */
  const tip = `exit_versions.json ${leg.state}: first sale ${leg.firstWord ?? "none"} (${fracWord(leg.frac)}), stop to your buy ${leg.beAfterFirst ? "after the first sale" : leg.beR != null ? `at +${leg.beR}R` : "never"}, trail ${EXIT_TRAIL_WORDS[leg.trail ?? ""] ?? leg.trail ?? "?"}, exit on ${EXIT_CLOSE_WORDS[leg.close ?? ""] ?? leg.close ?? "?"}, extension trims: ${leg.trims.join(", ") || "none"}.`;
  const trail = EXIT_TRAIL_WORDS[leg.trail ?? ""] ?? "the trail in the rule", close = EXIT_CLOSE_WORDS[leg.close ?? ""] ?? "the close rule";
  const rules: [string, string, string][] = [
    ["stop", "Your stop, −1 risk unit", "sell all; the copilot’s hard stop sits further below as a last line"],
    ...(leg.firstR != null ? [["first", `Sell into strength at ${firstPlain(leg.firstWord ?? "")}`, `sell ${fracWord(leg.frac)}${leg.beAfterFirst ? ", then move your stop to your buy" : ""}`] as [string, string, string]] : []),
    ...(leg.beR != null ? [["be", `Stop to your buy, ${sg(leg.beR)} risk units`, "keep the first stop until here, then move it to your buy price"] as [string, string, string]] : []),
    ["trail", "Trailing stop on the rest", `follow ${trail}; sell on ${close}`],
    ["time", "Time stop", "none in this rule: a holding is not sold for time alone"],
  ];
  return (
    <figure className="hc-ruler" data-leg={leg.state} title={tip}>
      <figcaption className="hc-rmood">{`When large caps are ${mood} (${STATE_WORD[leg.state] ?? leg.state.toLowerCase()})`}</figcaption>
      <div className="hc-rbar" aria-hidden="true">
        <i className="hc-r-exit" style={{ left: 0, width: `${X(-1)}%` }} />
        <i className="hc-r-hold" style={{ left: `${X(-1)}%`, width: `${X(trailFrom) - X(-1)}%` }} />
        <i className="hc-r-trail" style={{ left: `${X(trailFrom)}%`, width: `${100 - X(trailFrom)}%` }} />
        <b className="hc-r-stop" style={{ left: `${X(-1)}%` }} />
        <b className="hc-r-buy" style={{ left: `${X(0)}%` }} />
        {leg.firstR != null && <b className="hc-r-first" style={{ left: `${X(leg.firstR)}%` }} />}
        {leg.beR != null && <b className="hc-r-be" style={{ left: `${X(leg.beR)}%` }} />}
      </div>
      <div className="hc-rticks" aria-hidden="true">{[-1, 0, 1, 2, 3].map((r) => <em key={r} style={{ left: `${X(r)}%` }}>{r === 0 ? "your buy" : sg(r, 0)}</em>)}</div>
      <ol className="hc-rules">{rules.map(([k, a, b]) => <li key={k} data-rule={k}><i className={`hc-ri is-${k}`} /><b>{a}</b><span>{b}</span></li>)}</ol>
    </figure>
  );
}
