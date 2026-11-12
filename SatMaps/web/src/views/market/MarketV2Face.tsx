/* MARKET v2 face (overhaul v2 grammar pass, brief design/ux_overhaul/briefs/V2_MARKET_2026-11.md).
   One question: where is the market, and is it getting better or worse? One picture per block; numbers live in hovers.
   No blue here (MARKET has no ACT). Green/rust = rising/falling and tailwind/headwind only. */
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { StateRibbon } from "@/components/StateRibbon";
import { tierHeadline, MOOD_OF_STATE, PHASE_WORD, type Mood, type CalSession } from "@/lib/deskData";
import { stateVector } from "@/lib/polyEngine";
import { herdWord, MARKET_GAUGE_LABEL, marketGaugeWord } from "@/lib/plain";
import {
  backdropCells, betsCover, betsSeries, blockBars, calendarLine, calendarShort, cashBars, fiiWord, herdBandPos, holdDots, holdState, industryBars, ribbonWithGaps, riverDays, risersWon, sectorRows, specialSessions, tierBars,
  type RiverDay, type Special,
} from "./marketV2Data";
import "./market-v2.css";

type Ser = (number | null)[];
export interface V2Docs {
  ms: unknown;
  ds: { state?: { router?: string; effective_state?: string; small_mid_state?: string }; tonight_mood?: { mood?: string; effective_mood?: string } } | null;
  cal: { tonight_session?: string; sessions?: Record<string, CalSession> } | null;
  mon: { hist?: { d: string[]; adv: Ser; dec: Ser; a50: Ser }; bands?: Record<string, { p10: number; p50: number; p90: number }>; secHeat?: { d: string[]; rows: { sector: string; n: number; v: Ser }[] }; universe?: { n?: number } } | null;
  flow: unknown;
  fresh: unknown;
}

const SMALL = "(max-width: 760px)";
function useSmall(): boolean {
  const q = () => typeof window !== "undefined" && window.matchMedia?.(SMALL).matches === true;
  const [s, set] = useState(q);
  useEffect(() => { const m = window.matchMedia?.(SMALL); if (!m) return; const f = () => set(m.matches); m.addEventListener?.("change", f); return () => m.removeEventListener?.("change", f); }, []);
  return s;
}
type Obj = Record<string, unknown>;
const get = (o: unknown, ...p: string[]): unknown => p.reduce<unknown>((a, k) => (a && typeof a === "object" ? (a as Obj)[k] : undefined), o);
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) ? v : null);
const fmt = (v: number | null | undefined, d = 0) => (v == null ? "–" : v.toFixed(d));
const sgn = (v: number | null | undefined, d = 0) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);
/* scope words (common brief): none of MARKET's lists or charts has per-mood data in the payload, so each stays pooled and says so */
export const SCOPE = "all states (no per-mood data yet)";
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export const dayWord = (d: string) => `${Number(d.slice(8))} ${MON[Number(d.slice(5, 7)) - 1] ?? ""}`;
export const spWord = (sp: Special) => `${sp.kind.toLowerCase() === "muhurat" ? "Muhurat" : sp.kind.toLowerCase().replace(/_/g, " ")}${sp.minutes === 60 ? ", one hour" : sp.minutes ? `, ${sp.minutes} min` : ""}`;
/** Grey diagonal hatch for special-session columns (one-hour Muhurat etc.): a hatched column is never read as a full session. */
function HatchDef({ id }: { id: string }) {
  return <defs><pattern id={id} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="5" fill="rgba(143,143,134,0.30)" /><line x1="0" y1="0" x2="0" y2="5" stroke="#8f8f86" strokeWidth="2" /></pattern></defs>;
}

export function MarketV2Face({ docs }: { docs: V2Docs }) {
  const small = useSmall();
  const { ms, ds, cal } = docs;
  const router = String(get(ms, "router", "state", "value") ?? ds?.state?.router ?? "");
  const eff = ds?.state?.effective_state ?? null;
  const phase = String(get(ms, "phase", "value") ?? "");
  const days = num(get(ms, "days_since_flush", "value"));
  const tonight = String(cal?.tonight_session ?? get(ms, "session") ?? "");
  /* 9 Nov repair: today's cell carries the effective (small and mid) mood the headline names; the large-cap mood stays in its hover (router).
     Sessions missing from mood_calendar (4-6 Nov) are gap cells over the real session list (monitor hist dates), never skipped. */
  const effMood = (ds?.tonight_mood?.effective_mood as Mood | undefined) ?? (eff ? MOOD_OF_STATE[eff] : undefined) ?? (ds?.tonight_mood?.mood as Mood | undefined);
  const hd = docs.mon?.hist?.d;
  const ribbon = useMemo(() => ribbonWithGaps(cal?.sessions ?? {}, hd ?? [], tonight, small ? 40 : 120, { mood: effMood ?? MOOD_OF_STATE[router] ?? null, router: router || null, phase: phase || null }), [cal, hd, tonight, small, effMood, router, phase]);
  const gaps = ribbon.filter((c) => !c.today && c.mood == null).map((c) => c.date);
  const specials = useMemo(() => specialSessions(docs.fresh), [docs.fresh]);
  return (
    <main className="mk2" data-market-v2="1">
      <header className="mk2-head">
        <h1 data-el="MK2-HEAD" title={`decision_strip.state: small and mid ${ds?.state?.small_mid_state ?? "not read"}, effective ${eff ?? "not read"}, large caps ${router || "not read"}. Router sentence: ${String(get(ms, "router", "state", "label") ?? "not read")}`}>{tierHeadline(eff, "small")}</h1>
        <p className="mk2-tier" data-el="MK2-LARGE">{tierHeadline(router, "large")} · {PHASE_WORD[phase] ?? "phase not read"} · {days != null ? `${days} sessions since sharp fall` : "sessions since the last sharp fall not read"}</p>
      </header>
      <div className="mk2-ribbon" title={`Large-cap mood by session from mood_calendar (small and mid history not recorded yet); today's outlined cell = the small and mid (effective) mood, ${effMood ?? "not read"}, with large caps ${MOOD_OF_STATE[router] ?? "not read"} in its hover. Dotted top = bounce, tick = state changed. Hatched grey = session with no mood_calendar row${gaps.length ? ` (${gaps.join(", ")})` : ""}.`}>
        <span className="mk2-rlab" data-chart-label="1" data-el="MK2-RIBBON-LABEL">large caps, by session · today: small and mid{gaps.length ? " · hatched = no record" : ""}</span>
        <StateRibbon cells={ribbon} label={`Last ${ribbon.length} sessions by large-cap mood; today at the right edge in the small and mid mood`} />
      </div>
      <Backdrop ms={ms} />
      <div className="mk2-mid">
        <River docs={docs} small={small} specials={specials} />
        <div className="mk2-side">
          <Hold ms={ms} eff={eff} router={router} phase={phase} />
          <Money flow={docs.flow} specials={specials} />
        </div>
      </div>
      <Gauges ms={ms} special={!!specials[tonight]} />
      <div className="mk2-lead">
        <Sectors sec={docs.mon?.secHeat} />
        <Industries ms={ms} />
      </div>
      <div className="mk2-foot">
        <Herd ms={ms} />
        <p className="mk2-cal" data-el="MK2-CAL" title={calendarLine(ms, docs.fresh)}>{calendarShort(ms, docs.fresh)}</p>
      </div>
    </main>
  );
}

/* ---------- B1 backdrop L0-L7 ---------- */
function Backdrop({ ms }: { ms: unknown }) {
  const cells = backdropCells(ms);
  return (
    <section className="mk2-bd" data-el="MK2-BACKDROP" aria-label="Backdrop, seven layers" title={String(get(ms, "backdrop_sentence") ?? "backdrop sentence not in payload")}>
      {cells.map((c) => (
        <div key={c.id} className={`mk2-layer t-${c.tone}`} data-layer={c.id} title={c.hover}>
          <span className="mk2-ln" data-chart-label="1">{c.name}</span>
          <b className="mk2-lw" data-chart-label="1">{c.word ?? "not built yet"}</b>
          {c.band != null && <span className="mk2-band" aria-hidden="true"><i style={{ left: `${Math.max(0, Math.min(100, c.band))}%` }} /></span>}
        </div>
      ))}
    </section>
  );
}

/* ---------- B2 hero: breadth river ---------- */
const MOOD_FILL: Record<Mood, string> = { sunny: "#accab4", bumpy: "#ece7da", stormy: "#e1b2a5" };
function River({ docs, small, specials }: { docs: V2Docs; small: boolean; specials: Record<string, Special> }) {
  const count = small ? 60 : 120;
  const days: RiverDay[] = useMemo(() => riverDays(docs.mon?.hist ?? null, docs.cal?.sessions ?? null, count), [docs, count]);
  const band = docs.mon?.bands?.a50 ?? null;
  if (!days.length) return <section className="mk2-river" data-el="MK2-RIVER"><p className="mk2-grey">Rising and falling history not in payload (monitor).</p></section>;
  const W = small ? 420 : 940, H = 316, top = 4, mid = 104, half = 100, laneT = 240, laneH = 70;
  const max = Math.max(1, ...days.map((x) => Math.max(x.up ?? 0, x.dn ?? 0)));
  const bw = W / days.length;
  const y50 = (v: number) => laneT + laneH - (v / 100) * laneH;
  const pts = days.map((x, i) => (x.a50 == null ? null : `${(i * bw + bw / 2).toFixed(1)},${y50(x.a50).toFixed(1)}`)).filter(Boolean).join(" ");
  const last = days[days.length - 1]!;
  const won = risersWon(days), won10 = risersWon(days.slice(-10));
  const firstOfMonth = days.map((x, i) => (i > 0 && x.d.slice(5, 7) !== days[i - 1]!.d.slice(5, 7) ? i : -1)).filter((i) => i >= 0);
  const spIdx = days.map((x, i) => (specials[x.d] ? i : -1)).filter((i) => i >= 0);
  const spLast = spIdx.length ? specials[days[spIdx[spIdx.length - 1]!]!.d]! : null;
  return (
    <section className="mk2-river" data-el="MK2-RIVER">
      <h2 title={`monitor.json hist.adv / hist.dec / hist.a50, last ${days.length} sessions; wider NSE list of ${docs.mon?.universe?.n ?? "?"} names (EQ/BE, ≥ ₹1 cr a day). Background = mood that session (mood_calendar, large-cap basis; no shading = no mood_calendar row). More rose than fell on ${won} of the last ${days.length} sessions. Scope: ${SCOPE}.${spLast ? ` Hatched column = ${spLast.date} ${spWord(spLast)}: prices count, the session is not a full one.` : ""}`} data-el="MK2-RIVER-HEAD">More stocks rose than fell on {won10} of the last {Math.min(10, days.length)} sessions <span className="mk2-cap mk2-scope" data-scope="1">{SCOPE}</span></h2>
      <svg viewBox={`0 0 ${W} ${H}`} className="mk2-svg" role="img" aria-label="Rising stocks above the line, falling below, by session">
        {days.map((x, i) => x.mood && <rect key={`m${x.d}`} x={i * bw} y={top} width={bw + 0.3} height={half * 2} fill={MOOD_FILL[x.mood]} opacity={0.55} />)}
        {days.map((x, i) => <rect key={`u${x.d}`} className="mk2-up" data-up="1" x={i * bw + bw * 0.15} y={mid - ((x.up ?? 0) / max) * half} width={bw * 0.7} height={((x.up ?? 0) / max) * half}><title>{`${x.d}: ${x.up ?? "–"} rose, ${x.dn ?? "–"} fell`}</title></rect>)}
        {days.map((x, i) => <rect key={`d${x.d}`} className="mk2-dn" data-dn="1" x={i * bw + bw * 0.15} y={mid} width={bw * 0.7} height={((x.dn ?? 0) / max) * half}><title>{`${x.d}: ${x.dn ?? "–"} fell`}</title></rect>)}
        <line x1={0} x2={W} y1={mid} y2={mid} className="mk2-axis" />
        <path d={`M${W - Math.min(10, days.length) * bw},${top + 4} V${top} H${W} V${top + 4}`} className="mk2-bracket" />
        <text x={W - Math.min(10, days.length) * bw - 4} y={top + 10} textAnchor="end" className="mk2-tl mk2-tb mk2-halo" data-chart-label="1">last 10</text>
        <text x={4} y={top + 14} className="mk2-tl" data-chart-label="1">rose</text>
        <text x={4} y={mid + half - 4} className="mk2-tl" data-chart-label="1">fell</text>
        {firstOfMonth.map((i) => <g key={`t${i}`}><line x1={i * bw} x2={i * bw} y1={mid + half} y2={mid + half + 6} className="mk2-axis" /><text x={i * bw + 3} y={mid + half + 16} className="mk2-tl" data-chart-label="1">{MON[Number(days[i]!.d.slice(5, 7)) - 1]}</text></g>)}
        {band && <rect x={0} width={W} y={y50(band.p90)} height={y50(band.p10) - y50(band.p90)} className="mk2-usual"><title>{`usual band: ${band.p10.toFixed(0)}–${band.p90.toFixed(0)} above the 50-day, 10th–90th of sessions since 2016`}</title></rect>}
        <polyline points={pts} className="mk2-line" />
        {last.a50 != null && <><circle cx={W - bw / 2} cy={y50(last.a50)} r={4} className="mk2-dot" data-today-dot="1" /><text x={W - 6} y={y50(last.a50) - 8} textAnchor="end" className="mk2-tl mk2-tb" data-chart-label="1">{last.a50.toFixed(1)}% today</text></>}
        <text x={4} y={laneT + 12} className="mk2-tl mk2-halo" data-chart-label="1">above 50-day, wider list · grey = usual</text>
        {spIdx.length > 0 && <><HatchDef id="mk2-hatch-river" />{spIdx.map((i) => <rect key={`sp${i}`} x={i * bw} y={top} width={bw} height={half * 2} fill="url(#mk2-hatch-river)" data-special={days[i]!.d}><title>{`${days[i]!.d}: ${spWord(specials[days[i]!.d]!)} special session, not a full one; prices count, volume not compared`}</title></rect>)}</>}
        {spLast && <text x={W - 6} y={mid + half + 31} textAnchor="end" className="mk2-tl mk2-tb mk2-halo" data-chart-label="1" data-el="MK2-RIVER-SPECIAL">hatched: {dayWord(spLast.date)} {spWord(spLast)}</text>}
      </svg>
    </section>
  );
}

/* ---------- B3 will the mood hold ---------- */
function Hold({ ms, eff, router, phase }: { ms: unknown; eff: string | null; router: string; phase: string }) {
  const tr = get(ms, "transitions") as { p_holds?: Record<string, number | null>; median_run_sessions?: number | null; n_runs?: number | null; state?: string | null; not_covered?: string | null; asof?: string | null } | undefined;
  const dots = holdDots(tr);
  const runs = num(tr?.n_runs);
  const med = num(tr?.median_run_sessions);
  const stateWord = `large caps ${(MOOD_OF_STATE[router] ?? "not read")}, ${PHASE_WORD[phase] ?? "phase not read"}`;
  /* 9 Nov repair: a null n_runs is "not computed", never a count of 0 (review fix 1); no odds are carried forward from an older payload */
  const hs = holdState(tr);
  const asof = String(tr?.asof ?? get(ms, "session") ?? "");
  return (
    <section className="mk2-hold" data-el="MK2-HOLD" data-hold={hs.kind} title={`market_state.transitions: state ${tr?.state ?? "null"}, n_runs ${tr?.n_runs ?? "null"}, median ${med ?? "null"} sessions${tr?.not_covered ? `, not_covered "${tr.not_covered}"` : ""}. Measured on the large-cap state; small and mid (${eff ?? "not read"}) has no transition history yet.`}>
      <h2>Will this mood hold?</h2>
      {hs.kind === "none" ? <p className="mk2-grey" title={`Not computed for ${asof ? dayWord(asof) : "this session"}; payload reason: ${tr?.not_covered ?? "none given"}`}>Not computed: {hs.reason}.</p> : hs.kind === "few" ? <p className="mk2-grey">Not enough proof yet: {hs.runs} past runs of this state.</p> : (
        <>
          <svg viewBox="0 0 440 50" className="mk2-svg mk2-dots" role="img" aria-label="Chance the mood still holds after 5, 10 and 20 sessions">
            {dots.map((d, i) => {
              const cx = 24 + i * 145, r = d.p == null ? 0 : 3 + Math.sqrt(Math.max(0, d.p)) * 19;
              return (
                <g key={d.h} className="mk2-hd" data-p={d.p ?? ""}>
                  <title>{`chance it still holds after ${d.h} sessions: ${d.p == null ? "not computed" : (d.p * 100).toFixed(0)} in 100`}</title>
                  {d.p != null && d.p > 0 ? <circle cx={cx} cy={22} r={r} className="mk2-hdot" /> : <circle cx={cx} cy={22} r={4} className="mk2-hdot is-zero" />}
                  <text x={cx + 26} y={18} className="mk2-tl mk2-tb" data-chart-label="1">{d.h} sessions</text>
                  <text x={cx + 26} y={33} className="mk2-tl" data-chart-label="1">{d.word}</text>
                </g>
              );
            })}
          </svg>
          <p className="mk2-cap" title={`state measured: ${stateWord}; ${runs ?? "?"} past runs`}>Usually lasts {med ?? "–"} sessions (large-cap state)</p>
        </>
      )}
    </section>
  );
}

/* ---------- B8 who is buying (context, never a gate) ---------- */
function Money({ flow, specials }: { flow: unknown; specials: Record<string, Special> }) {
  if (!flow) return <section className="mk2-money" data-el="MK2-MONEY"><h2>Who is buying?</h2><p className="mk2-grey">Money context not in payload (flow panel).</p></section>;
  const bets = betsSeries(flow), cash = cashBars(flow), tiers = tierBars(flow), blocks = blockBars(flow);
  const banner = String(get(flow, "governance_banner") ?? "Context, not a trigger");
  const bc = betsCover(flow);
  return (
    <section className="mk2-money" data-el="MK2-MONEY" title={`${banner}: these readings describe the weather; they never pick a stock or change size. ${String(get(flow, "holistic_read") ?? "")}`}>
      <h2>Who is buying? <span className="mk2-cap mk2-scope" data-scope="1">{SCOPE}</span></h2>
      <div className="mk2-sm">
        {bc.covered ? (
          <Multiple cap={`Foreign futures long share, ${bets.pts.length} sessions`} hover={`flow_panel.positioning: long share ${fmt(bets.last, 1)} today; dashed = lowest tenth of its history (${fmt(bets.p10, 1)}); 5-session change ${fmt(num(get(flow, "positioning", "covering_change_5d_pp")), 1)} points`}>
            <Line pts={bets.pts.map((p) => p.v)} ref10={bets.p10} label={bets.last != null ? `${bets.last.toFixed(0)} today` : ""} />
          </Multiple>
        ) : (
          <Multiple cap="" hover={`Foreign futures long share: flow_panel.positioning.status NOT-COVERED; reason "${bc.raw ?? "not given"}". No line is drawn: no sessions on file in this payload.`}>
            <p className="mk2-grey" data-el="MK2-BETS-REASON">Foreign futures: {bc.reason}</p>
          </Multiple>
        )}
        <Multiple cap={`Foreign / domestic cash, ${cash.length} sessions`} hover={`flow_panel.cash.daily_series (₹ cr net): ${cash.map((c) => `${c.d} foreign ${sgn(c.fii)} / domestic ${sgn(c.dii)}${specials[c.d] ? ` (${spWord(specials[c.d]!)}, hatched)` : ""}`).join("; ")}. ${String(get(flow, "cash", "reason") ?? "")}`}>
          <PairBars rows={cash} specials={specials} />
        </Multiple>
        <Multiple cap="Return by size, 20 sessions" hover={`flow_panel.cap_spread: ${String(get(flow, "cap_spread", "sentence") ?? "")}; ${tiers.map((t) => `${t.label} ${sgn(t.v, 1)}`).join(", ")}`}>
          <HBars rows={tiers} unit="%" />
        </Multiple>
        <Multiple cap="Fund deals, 20 sessions" hover={`flow_panel.blocks: net ₹ cr by the stock's daily traded value (not market cap): ${blocks.map((b) => `${b.label} ${sgn(b.v)}`).join(", ")}. ${String(get(flow, "blocks", "classification_note") ?? "")}`}>
          <HBars rows={blocks} unit="" />
        </Multiple>
      </div>
    </section>
  );
}
function Multiple({ cap, hover, children }: { cap: string; hover: string; children: ReactNode }) {
  return <figure className="mk2-mult" title={hover}>{children}{cap && <figcaption>{cap}</figcaption>}</figure>;
}
function Line({ pts, ref10, label }: { pts: (number | null)[]; ref10: number | null; label: string }) {
  const W = 260, H = 70, vals = pts.filter((v): v is number => v != null);
  if (!vals.length) return <p className="mk2-grey">no history yet</p>;
  const lo = Math.min(...vals, ref10 ?? Infinity) - 2, hi = Math.max(...vals) + 2;
  const y = (v: number) => H - 4 - ((v - lo) / (hi - lo)) * (H - 8);
  const step = W / Math.max(1, pts.length - 1);
  const path = pts.map((v, i) => (v == null ? null : `${(i * step).toFixed(1)},${y(v).toFixed(1)}`)).filter(Boolean).join(" ");
  const lastV = vals[vals.length - 1]!;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="mk2-svg" role="img" aria-label="line">
      {ref10 != null && <line x1={0} x2={W} y1={y(ref10)} y2={y(ref10)} className="mk2-ref" />}
      <polyline points={path} className="mk2-line" />
      <circle cx={W - 2} cy={y(lastV)} r={3} className="mk2-dot" />
      <text x={W - 8} y={y(lastV) - 6} textAnchor="end" className="mk2-tl mk2-tb" data-chart-label="1">{label}</text>
    </svg>
  );
}
function PairBars({ rows, specials }: { rows: { d: string; fii: number | null; dii: number | null }[]; specials: Record<string, Special> }) {
  const W = 260, H = 70, mid = H / 2;
  if (!rows.length) return <p className="mk2-grey">no sessions on file</p>;
  const max = Math.max(1, ...rows.flatMap((r) => [Math.abs(r.fii ?? 0), Math.abs(r.dii ?? 0)]));
  const gw = W / rows.length;
  const bar = (v: number | null, x: number, cls: string) => { const h = (Math.abs(v ?? 0) / max) * (mid - 4); return <rect x={x} width={gw * 0.32} y={(v ?? 0) >= 0 ? mid - h : mid} height={h} className={cls} />; };
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="mk2-svg" role="img" aria-label="foreign and domestic cash bars">
      <line x1={0} x2={W} y1={mid} y2={mid} className="mk2-axis" />
      {rows.map((r, i) => <g key={r.d}>{bar(r.fii, i * gw + gw * 0.14, "mk2-fii")}{bar(r.dii, i * gw + gw * 0.5, "mk2-dii")}</g>)}
      {rows.some((r) => specials[r.d]) && <HatchDef id="mk2-hatch-cash" />}
      {rows.map((r, i) => specials[r.d] && <g key={`sp${r.d}`} data-special={r.d}><rect x={i * gw + 1} y={0} width={gw - 2} height={H} fill="url(#mk2-hatch-cash)"><title>{`${r.d}: ${spWord(specials[r.d]!)} special session; not a full session`}</title></rect><text x={W - 2} y={11} textAnchor="end" className="mk2-tl mk2-tb mk2-halo" data-chart-label="1">{specials[r.d]!.minutes === 60 ? "1 hr" : "special"}</text></g>)}
      <text x={2} y={11} className="mk2-tl mk2-tb mk2-halo" data-chart-label="1">foreign</text>
      <text x={2} y={H - 3} className="mk2-tl mk2-tg mk2-halo" data-chart-label="1">domestic</text>
    </svg>
  );
}
function HBars({ rows, unit }: { rows: { label: string; v: number | null }[]; unit: string }) {
  const W = 260, rh = 20, H = Math.max(rh, rows.length * rh + 4), lx = 72, mid = lx + 40;
  if (!rows.length) return <p className="mk2-grey">not in payload</p>;
  const max = Math.max(1, ...rows.map((r) => Math.abs(r.v ?? 0)));
  const span = W - mid - 52;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="mk2-svg" role="img" aria-label="bars">
      <line x1={mid} x2={mid} y1={0} y2={H} className="mk2-axis" />
      {rows.map((r, i) => {
        const v = r.v ?? 0, w = v >= 0 ? (Math.abs(v) / max) * span : Math.min(38, (Math.abs(v) / max) * span), x = v >= 0 ? mid : mid - w;
        return <g key={r.label}><text x={0} y={i * rh + 14} className="mk2-tl" data-chart-label="1">{r.label}</text><rect x={x} y={i * rh + 5} width={w} height={11} className={v >= 0 ? "mk2-up" : "mk2-dn"} /><text x={v >= 0 ? mid + w + 3 : mid + 3} y={i * rh + 14} className="mk2-tl" data-chart-label="1">{sgn(r.v, unit ? 1 : 0)}{unit}</text></g>;
      })}
    </svg>
  );
}

/* ---------- B4 nine readings ---------- */
/** The nine readings exactly as the classic face draws them (shared with the clean look, MarketClean.tsx, so no word or dot can differ). */
export interface GaugeCell { k: string; label: string; value: string; word: string; pct: number | null; title: string }
export function gaugeCells(ms: unknown, special: boolean): GaugeCell[] {
  /* "Moving together" has one definition on this screen (coherence rule 1): the absorption reading against its own history.
     The fixed-scale pair correlation (stateVector corr) said "low" while absorption said "normal"; it moves to "Read all values". */
  const ab = get(ms, "absorption") as { pc1_share_20d?: number; tercile_label?: string; tercile_cuts_pct?: number[]; n_history?: number } | undefined;
  const pc = num(ab?.pc1_share_20d);
  const herd = { k: "herd", label: "Moving as a herd", value: pc == null ? "not read" : `${(pc * 100).toFixed(1)}`, tip: `market_state.absorption: the biggest common factor explains ${pc == null ? "?" : (pc * 100).toFixed(1)} of 100 parts of stock moves over 20 sessions; thirds cut at ${ab?.tercile_cuts_pct?.join(" / ") ?? "?"} over ${ab?.n_history ?? "?"} sessions`, pct: herdBandPos(pc == null ? null : pc * 100, ab?.tercile_cuts_pct) };
  /* 9 Nov repair (review fix 4): inside the payload's own noise band (fii_dii.fii_noise_band) or on a special session, foreign cash reads "flat",
     one word for one fact with the backdrop's "funds mixed"; its dot sits at the middle of the band. */
  const fw = fiiWord(ms, special);
  const cells = stateVector(ms).filter((c) => c.k !== "router" && c.k !== "phase").map((c) => (c.k === "corr" ? herd : c.k === "fii" && fw?.flat ? { ...c, pct: 50, tip: `${c.tip} Inside the ±1,500 cr noise band (fii_dii.fii_noise_band)${special ? " on a special session" : ""}: word = flat, dot at the middle` } : c));
  /* 9 Nov repair (review fix 8): the payload carries no own-history percentiles for the three above-average shares (market_state.breadth
     pct_above_20d/50d/200d, 771-name list); monitor.bands a20/a50/a200 are for the wider 1,772-name list, a different series. So those three
     words stay thirds of 0-100 and the claim now says so; nerves and spread are against their own year, herd against its own thirds. */
  const THIRDS = "word = thirds of 0–100 (under 33 low, over 67 high), not its own history: percentiles for this series are not in the payload";
  const BASIS: Record<string, string> = { "breadth.pct_above_20d": THIRDS, "breadth.pct_above_50d": THIRDS, "breadth.pct_above_200d": THIRDS, vix: "word = thirds of its own year", dispersion: "word = thirds of its own year", herd: "word = thirds of its own history" };
  return cells.map((c) => ({ k: c.k, label: MARKET_GAUGE_LABEL[c.k] ?? c.label, value: c.value, pct: c.pct,
    word: c.k === "herd" ? herdWord(ab?.tercile_label) : c.k === "fii" && fw ? fw.word : marketGaugeWord(c.k, c.pct, c.value === "not read" ? null : Number.parseFloat(c.value)),
    title: `${c.label}: ${c.value}. ${c.tip}. ${BASIS[c.k] ? `${BASIS[c.k]}. ` : ""}Band position ${c.pct == null ? "not read" : Math.round(c.pct)} of 100; zones are descriptive, never a sizing rule.` }));
}
function Gauges({ ms, special }: { ms: unknown; special: boolean }) {
  const cells = gaugeCells(ms, special);
  return (
    <section className="mk2-gauges" data-el="MK2-GAUGES" aria-label="Nine readings: nerves, spread and herd against their own history; the three above-average shares by thirds of 100">
      {cells.map((c) => (
        <div key={c.k} className="mk2-g" data-k={c.k} title={c.title}>
          <span className="mk2-gl" data-chart-label="1">{c.label}</span>
          <b className="mk2-gw" data-chart-label="1">{c.word}</b>
          <span className="mk2-band" aria-hidden="true">{c.pct != null && <i style={{ left: `${Math.max(0, Math.min(100, c.pct))}%` }} />}</span>
        </div>
      ))}
    </section>
  );
}

/* ---------- B6 who leads: sector heat strip ---------- */
export const SHORT_SECTOR: Record<string, string> = { "Fast Moving Consumer Goods": "FMCG", "Consumer Discretionary": "Consumer disc.", "Information Technology": "IT", "Telecommunication": "Telecom", "Financial Services": "Financials" };
function shadeOf(v: number | null): string {
  /* sequential: darker green = more of the sector's stocks above their 50-day; leaders pop as dark rows, laggards fade to paper */
  if (v == null) return "transparent";
  return `rgba(47,125,79,${(0.06 + 0.86 * Math.max(0, Math.min(1, v / 70))).toFixed(2)})`;
}
function Sectors({ sec }: { sec: { d: string[]; rows: { sector: string; n: number; v: Ser }[] } | undefined }) {
  const rows = sectorRows(sec ?? null);
  if (!rows.length) return <section className="mk2-sec" data-el="MK2-SECTORS"><p className="mk2-grey">Sector history not in payload (monitor).</p></section>;
  const d = sec!.d;
  return (
    <section className="mk2-sec" data-el="MK2-SECTORS">
      <h2 data-rank-header="1">Which sectors lead? <span className="mk2-cap" title={`monitor.secHeat: share of each sector's stocks above their 50-day average, wider NSE list, ${d[0]} to ${d[d.length - 1]}; darker green = more of the sector's stocks above, paper = few; scope ${SCOPE}`}>ranked by share above 50-day · {d.length} sessions · <span className="mk2-scope" data-scope="1">{SCOPE}</span></span></h2>
      <div className="mk2-heat" role="img" aria-label="Sectors by session, green = most stocks above their 50-day average">
        {rows.map((r) => (
          <div key={r.sector} className="mk2-hr" data-sector={r.sector}>
            <span className="mk2-hl" data-chart-label="1" title={`${r.sector}: ${r.n} stocks`}>{SHORT_SECTOR[r.sector] ?? r.sector}</span>
            <span className="mk2-hc" style={{ gridTemplateColumns: `repeat(${r.v.length}, minmax(0, 1fr))` }}>
              {r.v.map((v, i) => <i key={i} style={{ background: shadeOf(r.n < 5 ? null : v) }} title={`${r.sector} ${d[i]}: ${v ?? "–"} of 100 above the 50-day`} />)}
            </span>
            <span className="mk2-hv" data-chart-label="1">{fmt(r.last)}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------- B7 industries lead / lag ---------- */
function Industries({ ms }: { ms: unknown }) {
  const bars = industryBars(ms);
  const uni = num(get(ms, "breadth", "universe", "value"));
  if (!bars.length) return <section className="mk2-ind" data-el="MK2-INDUSTRIES"><p className="mk2-grey">Industry leaders not in payload.</p></section>;
  return (
    <section className="mk2-ind" data-el="MK2-INDUSTRIES">
      <h2 data-rank-header="1">Industries leading and lagging <span className="mk2-cap" title={`market_state.groups 20d top / bottom, ${uni ?? "?"}-name list (market_state.breadth.universe); (unmapped) left out; scope ${SCOPE}`}>ranked by share up, 20 sessions · <span className="mk2-scope" data-scope="1">{SCOPE}</span></span></h2>
      <div className="mk2-bars">
        {bars.map((b) => (
          <div key={b.name} className={`mk2-ib s-${b.side}${b.small ? " is-small" : ""}`} data-share="1" data-n={b.n} data-unranked={b.small ? "true" : "false"} title={`${b.name}: ${b.share.toFixed(1)} of 100 up over 20 sessions; ${b.d5 != null ? `${b.d5.toFixed(0)} of 100 over 5 sessions; ` : ""}${b.n} stocks`}>
            <span className="mk2-il" data-chart-label="1">{b.name}</span>
            <span className="mk2-it"><i style={{ width: `${b.small ? 100 : Math.max(1, Math.min(100, b.share))}%` }} /></span>
            <span className="mk2-iv" data-chart-label="1">{b.small ? "n too small" : b.share.toFixed(0)}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

/* ---------- B5 how stocks behave ---------- */
function Herd({ ms }: { ms: unknown }) {
  /* the herd reading sits in the nine-reading row (Gauges); this line carries only the two sensors that do not exist yet */
  const missing = [get(ms, "vol", "garch_qml_vol_pct_rank") == null ? "jumpiness" : null, get(ms, "stop_trust", "band_active") == null ? "stop reliability" : null].filter(Boolean);
  if (!missing.length) return null;
  return (
    <div className="mk2-herd" data-el="MK2-HERD">
      <span className="mk2-grey" title={`market_state.vol: ${String(get(ms, "vol", "not_covered") ?? "null")} · market_state.stop_trust: ${String(get(ms, "stop_trust", "not_covered") ?? "null")}`}>{missing.map((m, i) => (i === 0 ? (m ?? "").charAt(0).toUpperCase() + (m ?? "").slice(1) : m)).join(", ")}: not built</span>
    </div>
  );
}
