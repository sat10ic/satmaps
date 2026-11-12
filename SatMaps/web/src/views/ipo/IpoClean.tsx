/* IPO in the clean look (12 Nov 2026): a native build in the DESK's language, drawn from scratch (not old blocks in new cards).
   Same documents and the same lib functions as the classic face (ipo.json through IpoScreen's lists, nearBuy / isWorth / verdictWord /
   rulerWords / nearHover from ipoPlain + IpoNearCards, moodRows / actionWords from IpoV2Face, changedGroups from IpoTilesV2,
   decision_strip.json / mood_calendar.json / market_state.json for the market band), all computed once in IpoScreen and handed in,
   so no number can differ between the looks. Drawn by question: a tile row; each listing near its 20-session high as a card with
   real daily candles since listing (buy line, base low, base shaded, listing day and lock-in expiries on the time axis); every
   listing on a base depth x base width map with the shallow-and-narrow corner shaded; the shallow-narrow base's record by market
   mood as bars with their likely range; what changed this week as sorted bars; the other listings as one stacked bar. The six
   classic drawers sit unchanged in the last card. */
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { buildRibbon, tierHeadline, MOOD_OF_STATE, type Mood } from "@/lib/deskData";
import { PHASE_WORDS } from "@/lib/plain";
import { Card, Tile } from "@/views/desk/DeskClean";
import { useWidth } from "@/views/command/commandFace";
import type { IpoItem } from "./IpoScreen";
import { CHECK_WORDS, CLASS_LABEL, fmtP, isWorth, nearHover, phraseOf, pivotWord, rulerWords, sg, verdictWord, type BarRow } from "./IpoNearCards";
import { IPO_LANE_ID, LANE_CLASS, actionWords, moodRows, type IpoCal, type IpoMState, type IpoStrip, type MoodRow } from "./IpoV2Face";
import { changedGroups } from "./IpoTilesV2";
import "@/views/desk/desk-clean.css";
import "@/views/tonight/tonight-clean.css";
import "@/views/command/command-clean.css";
import "./ipo-clean.css";

type Lock = { days: number; expires: string; daysToExpiry: number; standAside: boolean };
type IX = IpoItem & { depthPct?: number | null; durationD?: number | null; classNote?: string | null; lockIns?: { rows: Lock[]; standAside: boolean; basis: string } | null };
type Ser = { d: string[]; c: number[]; o?: number[]; h?: number[]; l?: number[] };

const day = (iso?: string | null) => { if (!iso) return "date not read"; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }); };
const short = (iso?: string | null) => { if (!iso) return ""; const d = new Date(`${iso}T00:00:00Z`); return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" }); };
const PHASE_PLAIN: Record<string, string> = { BOUNCE: "rebounding" }; /* same rule as the classic band */
const listWords = (xs: string[]) => (xs.length <= 1 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
/* plain words for the base, from the class the payload gave it (ipo.json items[].baseClass); nothing re-derived */
const depthWord = (c: string | null | undefined) => (!c ? null : c.startsWith("SHALLOW") ? "shallow" : c.startsWith("DEEP") ? "deep" : c === "BOTTOM_CARVING" ? "long repair" : null);
const widthWord = (c: string | null | undefined) => (!c ? null : c.endsWith("NARROW") ? "narrow" : c.endsWith("WIDE") ? "wide" : null);
/* classic change-group titles in plain words; same groups, same order */
const WEEK_WORD: Record<string, [string, "teal" | "amber", string]> = {
  "NEWLY SETUP READY (SPECIALIST)": ["became setup ready", "teal", "became setup ready"], "BROKE OUT": ["broke out above their buy point", "teal", "broke out"],
  "BASE FAILED": ["closed under their base low", "amber", "failed their base"], "NO LONGER SETUP READY (SPECIALIST)": ["no longer setup ready", "amber", "dropped from setup ready"],
};

export interface IpoCleanProps {
  ds: IpoStrip | null; cal: IpoCal | null; ms: IpoMState | null; marketReady: boolean; bandHover: string;
  session: string; answer: string; nNear: number; worthN: number; cards: IpoItem[]; closest: boolean; callOf: (s: string) => string | null;
  real: IpoItem[]; base0: IpoItem[]; restL: IpoItem[]; barRows: BarRow[]; nBase: number; nAbovePrice: number; nPriced: number; winMonths: number;
  classRules: Record<string, number> | null; onOpen: (s: string) => void; onPickState: (k: string) => void; onFilter: (syms: Set<string>, label: string) => void;
  drawers: ReactNode; drawerOpen: string | null;
}

export function IpoClean(p: IpoCleanProps) {
  const { ds, cal, ms, cards, callOf, onOpen } = p;
  const router = ds?.state.router ?? ms?.router?.state?.value ?? null;
  const eff = ds?.state.effective_state ?? ds?.state.small_mid_state ?? null;
  const phase = ms?.phase?.value ?? ds?.state.phase ?? null, days = ms?.days_since_flush?.value;
  const tonight = String(cal?.tonight_session ?? ms?.session ?? "");
  const cells = useMemo(() => (cal?.sessions ? buildRibbon(cal.sessions, tonight, 120, { mood: (ds?.tonight_mood?.mood as Mood | undefined) ?? (router ? MOOD_OF_STATE[router] ?? null : null), router, phase }) : []), [cal, tonight, ds, router, phase]);
  const large = `${tierHeadline(router, "large")}${phase ? ` · ${PHASE_PLAIN[phase] ?? PHASE_WORDS[phase] ?? phase.toLowerCase()}` : ""}${typeof days === "number" ? ` · ${days} sessions since the washout` : ""}`;
  const lane = ds?.lanes?.find((l) => l.id === IPO_LANE_ID) ?? null;
  const mood = (eff ? MOOD_OF_STATE[eff] : undefined) ?? null;
  const rows = moodRows(lane), now = rows.find((r) => r.mood === mood) ?? null;
  const worthXs = cards.filter((x) => isWorth(x, callOf(x.s)));
  const only = p.nNear - p.worthN;
  const sn = (p.real as IX[]).filter((x) => x.baseClass === LANE_CLASS);
  const groups = changedGroups(p.base0);
  const moreRef = useRef<HTMLDivElement | null>(null);
  const prevDrawer = useRef(p.drawerOpen);
  useEffect(() => { if (p.drawerOpen && p.drawerOpen !== prevDrawer.current) moreRef.current?.scrollIntoView({ block: "start", behavior: "smooth" }); prevDrawer.current = p.drawerOpen; }, [p.drawerOpen]);
  const win = `listed in the last ${p.winMonths} months`;

  return (
    <main className="dc ic" data-el="IC" data-screen="ipo-clean">
      <header className="dc-head ic-head">
        <div className="ic-headl">
          <h1>New listings</h1>
          <p className="ic-hero" data-el="IC-ANSWER">{p.answer}</p>
          {!p.marketReady ? <p className="dc-meta">Market read loading.</p> : !ds && !ms ? <p className="dc-meta" data-missing="1">Market read not built tonight.</p> :
            <p className="dc-meta" data-el="IC-META">{`${day(p.session)} close · `}<span data-el="IC-HEAD-SMALL" title={`decision_strip.json state.effective_state = ${eff}; small_mid_state = ${ds?.state.small_mid_state}. ${p.bandHover}`}>{tierHeadline(eff, "small")}</span>{" · "}<span data-el="IC-HEAD-LARGE">{large}</span></p>}
          <p className="ic-terms coherence-explainer" data-explains="buy point" data-el="IC-TERMS">
            <span title="Within 5% below the highest price of the prior 20 sessions, or breaking out today, above the IPO price, at least ₹1 Cr traded a day (ipoPlain.tsx nearBuy, unchanged). No base is needed, so this alone is not a buy. That high is called the buy point only once a base has formed.">near = within 5% below the 20-session high</span>{" · "}
            <span title="The IPO rules (decisions.json IPO_WINDOW lane) say Watch; or, when a listing has no IPO-rules row, the IPO specialist rates its base setup ready (ipo.json v = EDGE); or the shared check says Ready. Rule: IpoNearCards.tsx isWorth, unchanged.">worth watching = IPO rules: Watch, or setup ready</span>
          </p>
        </div>
        <div className="cc-mood ic-mood" data-el="IC-MOOD">
          <p className="cc-mood-h">{`Large-cap mood, last ${cells.length} sessions`}</p>
          {cells.length > 1 ? <div className="dc-ribbon cc-ribbon" data-el="IC-RIBBON" data-n={cells.length} role="img" aria-label={`Large-cap mood by session, last ${cells.length} sessions, today outlined at the right`}>
            {cells.map((x) => <i key={x.date} className={`is-${x.mood ?? "none"}${x.today ? " is-today" : ""}`} data-date={x.date} data-mood={x.mood ?? ""} title={`${day(x.date)}: ${x.mood ?? "not recorded"}${x.today ? " (today)" : ""}`} />)}
          </div> : <p className="dc-empty">Mood history not built yet.</p>}
          <p className="dc-legend cc-mood-k"><span><i className="is-sunny" />sunny</span><span><i className="is-bumpy" />bumpy</span><span><i className="is-stormy" />stormy</span><span>today outlined</span></p>
        </div>
      </header>

      <div className="dc-tiles" data-el="IC-TILES">
        <Tile el="IC-T-WORTH" tone="teal" label="Worth watching tonight" value={p.nNear ? <>{p.worthN}<small>{` of ${p.nNear}`}</small></> : "0"} sub={p.nNear ? "near their 20-session high and rated Watch or setup ready" : "no listing is near its 20-session high tonight"} />
        <Tile el="IC-T-ONLY" label="Only near their high" value={only} sub="within 5% below the 20-session high tonight, not rated Watch" />
        <Tile el="IC-T-WORKS" tone={now?.works ? "teal" : "ink"} label="Shallow-narrow base, this market" value={now ? now.verdict.replace(/ in \w+ markets$/, "") : "–"}
          sub={now ? `${now.mood} markets · ${now.n ?? 0} past cases, 20 sessions later` : "no study by market mood yet"} />
        <Tile el="IC-T-TONIGHT" label="Shallow-narrow setups tonight" value={lane ? lane.tonight_count ?? 0 : "–"} sub={lane ? `by the study's rule · ${sn.length} listings have this base today` : "no study lane tonight"} />
        <Tile el="IC-T-REST" label="Resting in a base" value={<>{p.nBase}<small>{` of ${p.real.length}`}</small></>} sub={`IPOs ${win}, today`} />
        <Tile el="IC-T-ABOVE" tone={p.nAbovePrice * 2 >= p.nPriced ? "teal" : "amber"} label="Above their IPO price" value={<>{p.nAbovePrice}<small>{` of ${p.nPriced}`}</small></>} sub={`IPOs ${win}, today's close`} />
      </div>

      <div className="dc-grid">
        <Card el="IC-NEARC" span="is-12"
          title={p.closest ? `1 · No listing is near its 20-session high tonight; the ${cards.length} closest are drawn` : worthXs.length ? `1 · ${listWords(worthXs.map((x) => x.s))} ${worthXs.length === 1 ? "is" : "are"} worth watching tonight${only ? `; ${only} more ${only === 1 ? "is" : "are"} only near ${only === 1 ? "its" : "their"} 20-session high` : ""}` : `1 · ${p.nNear} near their 20-session high tonight, none worth watching yet`}
          sub={<span data-rank-header data-scope="pooled" data-el="IC-RANK" title="Sorted worth watching first, then by distance to the 20-session high. The word at the top right of each card is the IPO rules' call (decisions.json IPO_WINDOW lane), else the IPO specialist word.">sorted: worth watching first · all states (no per-mood data yet)</span>}>
          <div className="ic-cards" data-el="IC-CARDS" data-n={cards.length}>{cards.map((x, i) => <ListingCard key={x.s} x={x as IX} rank={i + 1} call={callOf(x.s)} closest={p.closest} session={p.session} onOpen={onOpen} />)}</div>
          <p className="dc-legend ic-key"><span><i className="is-teal ic-sq" />up day</span><span><i className="ic-k-down ic-sq" />down day</span><span><i className="ic-k-base" />the base</span><span><i className="ic-k-buy" />buy level (20-session high once a base forms)</span><span><i className="ic-k-low" />base low: wrong below it</span><span><i className="ic-k-ipo" />IPO price</span><span><i className="ic-k-lock" />lock-in end (estimated from listing date, not confirmed)</span></p>
        </Card>

        <Card el="IC-MAPC" span="is-7" title={sn.length ? `2 · ${sn.length} ${sn.length === 1 ? "listing has" : "listings have"} a shallow and narrow base: ${listWords(sn.map((x) => x.s))}` : "2 · No listing has a shallow and narrow base today"}
          sub={`One dot per IPO ${win} · across = base width in sessions since its high · down = how far it fell from that high · shaded = shallow and narrow (up to ${p.classRules?.shallowMaxDepth ?? 20}% deep, ${p.classRules?.shallowNarrowMaxD ?? 15} sessions or fewer)`}>
          <BaseMap L={p.real as IX[]} rules={p.classRules} cards={new Set(cards.map((x) => x.s))} onOpen={onOpen} />
        </Card>

        <Card el="IC-RECORDC" span="is-5" title={now ? `3 · The shallow-narrow base: ${now.verdict.charAt(0).toLowerCase()}${now.verdict.slice(1)} (${now.n ?? 0} past cases)` : "3 · Does the shallow-narrow base work in this market?"}
          sub={`Past shallow-narrow bases, gain over random picks 20 sessions later, by market mood${rows.find((r) => r.asof) ? ` · studies to ${short(rows.find((r) => r.asof)?.asof)}` : ""}`}>
          <Record rows={rows} mood={mood} lane={lane} cards={cards} />
        </Card>

        <Card el="IC-WEEKC" span="is-7" title={`4 · This week: ${groups.map(([t, , A]) => `${A.length} ${WEEK_WORD[t]?.[2] ?? t.toLowerCase()}`).join(", ")}`}
          sub="IPOs that still trade, changes over the last 5 sessions · sorted, most names first · tap a name to open it">
          <Week groups={groups} onOpen={onOpen} onFilter={p.onFilter} />
        </Card>

        <Card el="IC-RESTC" span="is-5" title={`5 · The other ${p.restL.length}: ${p.barRows.map((r) => `${r.n} ${r.label}`).join(", ")}`}
          sub="today · all states (no per-mood data yet) · not near their 20-session high · tap a part to list those names">
          <RestBar total={p.restL.length} rows={p.barRows} onPick={p.onPickState} />
        </Card>

        <Card el="IC-MORE" span="is-12" title="Explain this screen" sub="Every listing, what to do, what changed, leaders before price, what happened after a breakout, and the base shapes, in full">
          <div className="ic-drawers" ref={moreRef}>{p.drawers}</div>
        </Card>
      </div>
      <p className="dc-foot" title="Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations.">Analytics, not advice</p>
    </main>
  );
}

/* ---------- 1 · one card per listing near its 20-session high: real candles since listing ---------- */
function useSeries(sym: string): Ser | null | undefined {
  const [s, set] = useState<Ser | null | undefined>(undefined);
  useEffect(() => {
    let alive = true; set(undefined);
    fetch(`/data/ipo_series/${encodeURIComponent(sym)}.json`).then((r) => { if (!r.ok) throw new Error(String(r.status)); return r.json() as Promise<Ser>; })
      .then((j) => { if (alive) set(j?.d?.length ? j : null); }).catch(() => { if (alive) set(null); });
    return () => { alive = false; };
  }, [sym]);
  return s;
}
function ListingCard({ x, rank, call, closest, session, onOpen }: { x: IX; rank: number; call: string | null; closest: boolean; session: string; onOpen: (s: string) => void }) {
  const S = useSeries(x.s);
  const [ref, W] = useWidth<HTMLDivElement>(340);
  const worth = isWorth(x, call), word = verdictWord(x, call), { left, right } = rulerWords(x);
  const pivot = x.pivot ?? x.close, ref0 = x.issue ?? x.ldc, low = x.baseLow ?? null;
  const passes = x.checks.filter((c) => c[1]).length;
  const n = S?.d.length ?? 0, ohlc = !!(S && S.o && S.h && S.l && S.o.length === n && S.h.length === n && S.l.length === n);
  const H = 200, PL = 4, PR = 4, T = 8, B = 48;
  const highs = S ? (ohlc ? S.h! : S.c) : [], lows = S ? (ohlc ? S.l! : S.c) : [];
  const shade = x.age >= 5 && x.depth != null;
  const shTop = x.top, shBot = x.top * (1 - (x.depth ?? 0) / 100);
  const vals = [...highs, ...lows, pivot, ref0, ...(low != null ? [low] : []), ...(shade ? [shTop, shBot] : [])];
  let lo = Math.min(...vals), hi = Math.max(...vals); const pad = (hi - lo) * 0.05 || hi * 0.02; lo -= pad; hi += pad;
  const step = n ? (W - PL - PR) / n : 1, bw = Math.max(1.2, Math.min(8, step * 0.62));
  const X = (i: number) => PL + (i + 0.5) * step, Y = (v: number) => T + (1 - (v - lo) / (hi - lo || 1)) * (H - T - B);
  const locks = x.lockIns?.rows ?? [];
  const idxOf = (d: string) => (S ? S.d.findIndex((t) => t >= d) : -1);
  const inside = S ? locks.filter((k) => k.expires >= S.d[0]! && k.expires <= S.d[n - 1]!) : [];
  const ahead = locks.filter((k) => !S || k.expires > (S.d[n - 1] ?? session)).filter((k) => k.daysToExpiry >= 0);
  const dp = x.depthPct ?? null, wd = x.durationD ?? null, dw = depthWord(x.baseClass), ww = widthWord(x.baseClass);
  const buyLab = `${x.inBase ? "buy" : "high"} ₹${fmtP(pivot)}`;
  return (
    <div className={`ic-card${worth ? " is-worth" : ""}`} data-el="IC-CARD" data-sym={x.s} data-rank={rank} data-worth={worth ? "1" : "0"} data-verdict={word} data-pivot={pivot} data-low={low ?? ""}
      data-dist={x.dist ?? ""} data-passes={passes} data-class={x.baseClass ?? ""} data-depth={dp ?? ""} data-width={wd ?? ""} data-bars={n} data-kind={S === undefined ? "loading" : S === null ? "none" : ohlc ? "ohlc" : "closes"}
      data-locks={locks.map((k) => k.expires).join(",")} title={nearHover(x, call)}>
      <div className="ic-card-h">
        <button type="button" className="tn-sym ic-csym" data-sym={x.s} onClick={() => onOpen(x.s)}>{x.s}</button>
        {closest && <em className="ic-closest" data-share="label">closest, not there yet</em>}
        <span className={`ic-vw${worth ? " is-worth" : ""}`} data-el="IC-VERDICT">{word}</span>
      </div>
      <div className="ic-chart" ref={ref} onClick={() => onOpen(x.s)}>
        {S === undefined ? <p className="dc-empty">Loading prices…</p> : S === null || n < 1 ? <p className="dc-empty">No daily prices for this listing in this copy.</p> :
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${x.s}: daily ${ohlc ? "candles" : "closes"} since listing, ${n} sessions`}>
          <title>{`${x.s}: ${n} sessions from ${day(S.d[0])} to ${day(S.d[n - 1])} (ipo_series/${x.s}.json) · ${pivotWord(x)} ₹${fmtP(pivot)} · ${left} · ${x.issue ? "IPO" : "day-1"} price ₹${fmtP(ref0)}`}</title>
          {shade && <rect className="ic-base" x={X(Math.max(0, n - 1 - x.since)) - step / 2} width={Math.max(step, W - PR - (X(Math.max(0, n - 1 - x.since)) - step / 2))} y={Y(shTop)} height={Math.max(2, Y(shBot) - Y(shTop))} data-mark="base" />}
          <line className="ic-list" x1={X(0)} x2={X(0)} y1={T} y2={H - B} data-mark="listed" />
          {inside.map((k) => { const i = idxOf(k.expires); return <line key={k.expires} className="ic-lock" x1={X(i)} x2={X(i)} y1={T} y2={H - B + 4} data-mark="lock" data-date={k.expires}><title>{`Estimate: anchor lock-in (${k.days} days) likely ended about ${day(k.expires)}. ${x.lockIns?.basis ?? ""}`}</title></line>; })}
          <line className="ic-ipo" x1={PL} x2={W - PR} y1={Y(ref0)} y2={Y(ref0)} data-mark="ipo" />
          {low != null && <line className="ic-low" x1={PL} x2={W - PR} y1={Y(low)} y2={Y(low)} data-mark="low" />}
          <line className="ic-buy" x1={PL} x2={W - PR} y1={Y(pivot)} y2={Y(pivot)} data-mark="buy" />
          {S.d.map((d, i) => { const c = S.c[i]!, o = ohlc ? S.o![i]! : i ? S.c[i - 1]! : c, h = ohlc ? S.h![i]! : Math.max(o, c), l = ohlc ? S.l![i]! : Math.min(o, c), up = c >= o;
            return <g key={d} className={`dc-cdl ${up ? "is-up" : "is-down"}${i === 0 ? " is-first" : ""}`}>{h > Math.max(o, c) || l < Math.min(o, c) ? <line x1={X(i)} x2={X(i)} y1={Y(h)} y2={Y(l)} /> : null}<rect x={X(i) - bw / 2} width={bw} y={Y(Math.max(o, c))} height={Math.max(1, Math.abs(Y(o) - Y(c)))} /></g>; })}
          <text className="ic-lab is-buy" x={W - PR} y={Y(pivot) - 4} textAnchor="end">{buyLab}</text>
          {low != null && <text className="ic-lab is-low" x={W - PR} y={Math.min(H - B - 2, Y(low) + 13)} textAnchor="end">{`₹${fmtP(low)}`}</text>}
          <text className="ic-lab" x={PL + 2} y={Y(ref0) > T + 14 ? Y(ref0) - 4 : Y(ref0) + 13}>{`${x.issue ? "IPO" : "day-1"} ₹${fmtP(ref0)}`}</text>
          <text className="ic-tick" x={X(0)} y={H - 32} data-share="label">{`listed ${short(x.listed)}`}</text>
          {(() => { const boxes: [number, number, number][] = [[X(0) - 2, X(0) + 92, H - 32]]; return inside.map((k) => { const xx = X(idxOf(k.expires)), end = xx > W - 130, b0 = end ? xx - 126 : xx + 3, b1 = b0 + 123;
            let y = H - 32; while (y < H - 4 && boxes.some(([a, c, yy]) => yy === y && a < b1 && b0 < c)) y += 14; boxes.push([b0, b1, y]);
            return <text key={k.expires} className="ic-tick is-lock" data-share="label" x={end ? xx - 3 : xx + 3} y={y} textAnchor={end ? "end" : "start"} data-date={k.expires}>{`lock-in, est. ${short(k.expires)}`}<title>{`Estimate: anchor lock-in (${k.days} days) likely ended about ${day(k.expires)}. ${x.lockIns?.basis ?? ""}`}</title></text>; }); })()}
        </svg>}
      </div>
      <p className="ic-base-n" data-el="IC-BASE">
        <b>{dp == null || wd == null ? "no base measured yet" : `${Math.round(dp)}% below its high over ${wd} ${wd === 1 ? "session" : "sessions"}`}</b>
        {dw || ww ? <span data-share="label">{[dw, ww].filter(Boolean).join(" and ")}</span> : null}
      </p>
      <p className="ic-dist" data-el="IC-DIST"><span data-share="label">today ₹{fmtP(x.close)}</span>{" · "}<b>{right}</b></p>
      <p className="ic-low-l" data-el="IC-LOW">{left}</p>
      <p className="ic-checks" title={x.checks.map((c, i) => `${c[1] ? "✓" : "✕"} ${CHECK_WORDS[i] ?? c[0]}: ${c[2]}`).join("\n")}>
        <span className="ic-pips" role="img" aria-label={`${passes} of 5 IPO checks pass`}>{x.checks.map((c, i) => <i key={i} className={c[1] ? "is-pass" : ""} data-pass={c[1] ? "1" : "0"} />)}</span>
        <span data-share="label">{`${passes} of 5 checks pass`}</span><span className="ic-class" data-el="IC-PHRASE" data-share="label">{phraseOf(x)}</span>
      </p>
      <p className="ic-ipo-l" data-el="IC-GAIN"><span data-share="label">{x.issue ? "IPO price" : "day-1 close"}</span> ₹{fmtP(ref0)} · <b className={(x.retI ?? x.retL) >= 0 ? "is-up" : "is-dn"}>{`${sg(x.retI ?? x.retL)} since, to today's close`}</b></p>
      {ahead.map((k) => <p key={k.expires} className="ic-lockl" data-share="label" data-el="IC-LOCK-AHEAD" data-date={k.expires} title={`Estimate: anchor lock-in (${k.days} days) likely ends about ${day(k.expires)}. ${x.lockIns?.basis ?? ""}`}><i />{`Lock-in likely ends about ${short(k.expires)} (estimate, in ${k.daysToExpiry} ${k.daysToExpiry === 1 ? "day" : "days"})`}</p>)}
    </div>
  );
}

/* ---------- 2 · every listing: base width across, depth down, the shallow-and-narrow corner shaded ---------- */
function BaseMap({ L, rules, cards, onOpen }: { L: IX[]; rules: Record<string, number> | null; cards: Set<string>; onOpen: (s: string) => void }) {
  const [ref, W] = useWidth<HTMLDivElement>(720);
  const XM = 60, YM = 60, H = 330, PL = 40, PR = 14, T = 26, B = 40;
  const dMax = rules?.shallowMaxDepth ?? 20, wMax = rules?.shallowNarrowMaxD ?? 15;
  const X = (v: number) => PL + (Math.min(XM, Math.max(0, v)) / XM) * (W - PL - PR), Y = (v: number) => T + (Math.min(YM, Math.max(0, v)) / YM) * (H - T - B);
  const pts = L.filter((x) => x.depthPct != null && x.durationD != null).map((x) => ({ x, k: x.baseClass === LANE_CLASS ? "sn" : !x.baseClass ? "young" : "other" }))
    .sort((a, b) => (a.k === "sn" ? 1 : 0) - (b.k === "sn" ? 1 : 0));
  /* shallow-narrow names in a column just right of the shaded corner, each tied to its dot by a thin leader */
  const snPts = pts.filter((z) => z.k === "sn").sort((a, b) => a.x.depthPct! - b.x.depthPct!);
  const colX = Math.min(X(wMax) + 14, W - PR - 96);
  const labs = snPts.map((q, i) => ({ s: q.x.s, lx: colX, ly: Y(0) + 34 + i * 16, x: X(q.x.durationD!), y: Y(q.x.depthPct!) }));
  const corner = pts.filter((q) => q.x.depthPct! <= dMax && q.x.durationD! <= wMax), inCorner = corner.length;
  const cSn = corner.filter((q) => q.k === "sn").length, cFlag = corner.filter((q) => q.x.baseClass === "IPO_FLAG").length, cYoung = corner.filter((q) => q.k === "young").length, cOther = inCorner - cSn - cFlag - cYoung;
  const cornerText = `Shaded corner: ${inCorner} ${inCorner === 1 ? "dot" : "dots"}; ${cSn} ${cSn === 1 ? "is a shallow-narrow base" : "are shallow-narrow bases"}, the rest are ${[cFlag ? `${cFlag} ${cFlag === 1 ? "flag" : "flags"}` : "", cYoung ? `${cYoung} ${cYoung === 1 ? "base" : "bases"} under ${rules?.minBaseD ?? 5} sessions old` : "", cOther ? `${cOther} of another kind` : ""].filter(Boolean).join(" and ") || "none"}.`;
  return (
    <div className="ic-map" ref={ref} data-el="IC-MAP" data-n={pts.length}>
      <p className="ic-cornerl" data-el="IC-CORNER" data-n={inCorner} data-sn={cSn} data-flag={cFlag} data-young={cYoung} data-other={cOther}>{cornerText}</p>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${pts.length} IPOs by base width and depth`}>
        <rect className="ic-corner" x={X(0)} y={Y(0)} width={X(wMax) - X(0)} height={Y(dMax) - Y(0)} />
        {[0, 20, 40, 60].map((v) => <g key={v}><line className="ic-grid" x1={PL} x2={W - PR} y1={Y(v)} y2={Y(v)} /><text className="ic-tick" x={PL - 6} y={Y(v) + 4} textAnchor="end">{`${v}%`}</text></g>)}
        {[0, 15, 30, 45, 60].map((v) => <text key={v} className="ic-tick" x={X(v)} y={H - B + 16} textAnchor={v === 0 ? "start" : v === 60 ? "end" : "middle"}>{v === 60 ? "60+" : v}</text>)}
        <text className="ic-tick" x={PL} y={H - 6}>narrow ←</text><text className="ic-tick" x={W - PR} y={H - 6} textAnchor="end" data-share="label">→ wider: sessions since its high</text>
        <text className="ic-tick" x={4} y={14}>↓ deeper: fall from its high</text>
        <text className="ic-ctag" x={colX} y={Y(0) + 14}>shallow-narrow bases</text>
        {labs.map((l) => <line key={`k${l.s}`} className="ic-leader" x1={l.x} y1={l.y} x2={l.lx - 3} y2={l.ly - 4} />)}
        {pts.map(({ x, k }) => (
          <circle key={x.s} data-sym={x.s} data-kind={k} data-depth={x.depthPct!} data-width={x.durationD!} className={`ic-dot is-${k}${cards.has(x.s) ? " is-card" : ""}`} cx={X(x.durationD!)} cy={Y(x.depthPct!)} r={k === "sn" ? 5.5 : 3.6} onClick={() => onOpen(x.s)}>
            <title>{`${x.s} · ${x.depthPct!.toFixed(1)}% below its high, ${x.durationD} sessions since it · ${x.baseClass ? CLASS_LABEL[x.baseClass] ?? x.baseClass : `no base class yet${x.classNote ? ` (${x.classNote})` : ""}`}${cards.has(x.s) ? " · on the cards above" : ""}`}</title>
          </circle>))}
        {labs.map((l) => <text key={l.s} className="ic-plab" x={l.lx} y={l.ly} role="button" tabIndex={0} data-sym={l.s} onClick={() => onOpen(l.s)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onOpen(l.s); } }}>{l.s}</text>)}
      </svg>
      <p className="dc-legend ic-key"><span><i className="is-teal" />shallow-narrow base</span><span><i className="ic-k-ink" />another base</span><span><i className="ic-k-hollow" />base under 5 sessions old, no class yet</span><span><i className="ic-k-ring" />on the cards above</span></p>
      <p className="dc-sub">{`A flag, or a base under ${rules?.minBaseD ?? 5} sessions old, counts as its own kind first, so some dots in the shaded corner are not shallow-narrow. A fall of 60% or more sits on the bottom line; 60 sessions or more on the right edge.`}</p>
    </div>
  );
}

/* ---------- 3 · the base's record by market mood: bar = gain over random picks, line = likely range ---------- */
function Record({ rows, mood, lane, cards }: { rows: MoodRow[]; mood: Mood | null; lane: (NonNullable<IpoStrip["lanes"]>[number]) | null; cards: IpoItem[] }) {
  if (!lane || !rows.length) return <p className="dc-empty" data-el="IC-RECORD">No IPO lane by mood yet · built when the nightly conditions IPO studies by state.</p>;
  const vs = rows.flatMap((r) => [r.lo, r.hi, r.mean].filter((v): v is number => v != null));
  const lo = Math.min(0, ...vs) - 0.1, hi = Math.max(0.5, ...vs) + 0.1, X = (v: number) => `${((v - lo) / (hi - lo)) * 100}%`;
  const k = cards.filter((t) => t.baseClass === LANE_CLASS).length;
  const act = actionWords(lane.action);
  return (
    <div className="ic-record" data-el="IC-RECORD">
      {rows.map((r) => (
        <div key={r.mood} className={`ic-rrow${r.mood === mood ? " is-now" : ""}`} data-mood={r.mood} data-n={r.n ?? ""} data-mean={r.mean ?? ""} data-lo={r.lo ?? ""} data-hi={r.hi ?? ""} data-verdict={r.verdict} data-works={r.works ? "1" : "0"} data-bar={r.proof && r.mean != null ? "1" : "0"} title={r.hover}>
          <span className="ic-rname"><b>{r.mood}</b>{r.mood === mood && <em>this market</em>}</span>
          <span className="ic-rtrack">
            <i className="ic-zero" style={{ left: X(0) }} />
            {r.proof && r.mean != null ? <>
              {r.lo != null && r.hi != null && <i className="ic-whisk" style={{ left: X(r.lo), width: `calc(${X(r.hi)} - ${X(r.lo)})` }} />}
              <i className={`ic-rbar${r.works ? " is-works" : ""}`} style={{ left: X(Math.min(0, r.mean)), width: `calc(${X(Math.max(0, r.mean))} - ${X(Math.min(0, r.mean))})` }} />
            </> : <span className="ic-rnone">not enough cases to draw</span>}
          </span>
          <span className="ic-rval">{r.mean == null ? "–" : `${r.mean >= 0 ? "+" : "−"}${Math.abs(r.mean).toFixed(2)}`}</span>
          <span className={`ic-rverdict${r.works ? " is-up" : ""}`}>{r.verdict}</span>
          <span className="ic-rn">{`${r.n ?? 0} cases`}</span>
        </div>))}
      <p className="dc-legend ic-raxis"><span><i className="is-teal ic-sq" />works</span><span><i className="ic-k-grey ic-sq" />not proven</span><span>bar = gain over random picks 20 sessions later, in daily ranges · line = likely range · centre rule = no better than random</span></p>
      <p className="ic-rline" data-el="IC-LANE-TONIGHT" title={`decision_strip.json lanes[${lane.id}].tonight_count = ${lane.tonight_count}${lane.action ? `; action = ${lane.action}${act ? ` (${act})` : ""}` : ""}. Cards of this class above: ${k} of ${cards.length} (ipo.json items[].baseClass).`}>
        <b>{lane.tonight_count}</b>{` shallow-narrow setups tonight; ${k ? `${k} of the ${cards.length}` : `none of the ${cards.length}`} cards above`}{act ? ` · size rule if one fires: ${act}` : ""}</p>
      <p className="ic-rline" data-el="IC-PAPER" title="decision_strip.json lanes[IPO_SHALLOW_NARROW].by_mood[].live_n is empty: no forward paper trades of this base are logged yet, so there is no won / lost / open count.">Paper record: no paper trades of this base logged yet, so nothing won, lost or open.</p>
      <p className="ic-rline ic-young" data-el="IC-YOUNG" title="Under 5 sessions old: verdict forced to Watch ('listing week'), and the breakout flag cannot fire. A base under 5 sessions old gets no class, so its breakout is not permitted. Average daily range (ADR) needs 5 sessions; rules that use it stay off until then. Tightness band for the right side of a base = the larger of 12% or 2.2× its own ADR. The 5% near-zone and 15% wait-zone are fixed for every listing.">Young listings: watch-only for 5 sessions; no breakout before a 5-session base; tightness band max(12%, 2.2× daily range).</p>
    </div>
  );
}

/* ---------- 4 · what changed this week: sorted bars, names as buttons ---------- */
function Week({ groups, onOpen, onFilter }: { groups: ReturnType<typeof changedGroups>; onOpen: (s: string) => void; onFilter: (s: Set<string>, label: string) => void }) {
  const order = groups.map((g, i) => ({ g, i })).sort((a, b) => b.g[2].length - a.g[2].length || a.i - b.i);
  const max = Math.max(1, ...groups.map((g) => g[2].length));
  return (
    <ol className="ic-week" data-el="IC-WEEK">
      {order.map(({ g: [t, , A, note] }) => { const [w, tone] = WEEK_WORD[t] ?? [t.toLowerCase(), "teal", ""]; return (
        <li key={t} className="ic-wrow" data-group={t} data-n={A.length} data-names={A.map((x) => x.s).join(",")}>
          <span className="ic-wlab">{w}</span>
          <span className="ic-wbar"><i className={`is-${tone}`} style={{ width: `${(100 * A.length) / max}%` }} /><b>{A.length}</b></span>
          <span className="ic-wnames">{A.slice(0, 3).map((x) => <button key={x.s} type="button" className="ic-chip" data-sym={x.s} title={x.why} onClick={() => onOpen(x.s)}>{x.s}<em>{`${note(x)}${/%/.test(note(x)) ? " today" : ""}`}</em></button>)}
            {A.length > 3 && <button type="button" className="dc-ghost" onClick={() => onFilter(new Set(A.map((x) => x.s)), `${t.toLowerCase()} (${A.length})`)}>{`+${A.length - 3} more: list them`}</button>}
            {!A.length && <span className="ic-none">none this week</span>}</span>
        </li>); })}
    </ol>
  );
}

/* ---------- 5 · the others as one stacked bar; each part opens its list ---------- */
function RestBar({ total, rows, onPick }: { total: number; rows: BarRow[]; onPick: (k: string) => void }) {
  return (
    <div className="ic-rest" data-el="IC-REST" data-total={total} title={`${total} not near their 20-session high (the price rule behind the cards). Resting = building a base, sideways after the listing run. Rising or falling = above or below its 20-session average. Tap a part to list those names.`}>
      <div className="ic-rbarw" role="group" aria-label={`${total} not near their 20-session high`}>
        {rows.filter((r) => r.n > 0).map((r) => <button key={r.k} type="button" className={`ic-seg is-${r.k}`} data-seg={r.k} data-n={r.n} style={{ width: `${(100 * r.n) / Math.max(1, total)}%` }} onClick={() => onPick(r.k)} title={`${r.n} ${r.label}: list them`} />)}
      </div>
      <div className="ic-rlab">{rows.map((r) => <button key={r.k} type="button" className={`is-${r.k}`} onClick={() => onPick(r.k)}><i /><b>{r.n}</b>{` ${r.label}`}</button>)}</div>
      <p className="dc-legend ic-key"><span><i className="ic-k-grey ic-sq" />resting = in a base, not near its high</span><span><i className="is-teal ic-sq" />rising = above its 20-session average</span><span><i className="is-amber ic-sq" />falling = below it</span></p>
    </div>
  );
}
